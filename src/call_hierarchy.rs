//! Bounded, live-source direct callers and callees.
use crate::{local_import, search, source_range::ByteSpan as Span, walker};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, HashSet, btree_map::Entry},
    path::{Path, PathBuf},
    rc::Rc,
};

pub(crate) mod changes;
#[path = "verified_call_path.rs"]
pub(crate) mod verified_call_path;

const LIMITS: &[&str] = &[
    "Unwritten JS/TS named function bindings (excluding shared parameters with mapped arguments); named callers, separate anonymous invocation sites, direct identifier calls and immutable const aliases only (up to 32 alias propagation rounds)",
    "Direct relative named imports of directly exported functions; verified literal local workspace exports; callees can follow one explicit relative TypeScript named re-export; no default or namespace imports",
    "Deferred instance-field values have no supported named caller; namespace members are not module exports; explicit JS imports from TypeScript with competing typed sources and extensionless imports with competing declaration files are unresolved",
    "No member, dynamic, callback or CommonJS dispatch; eval/with-containing files are skipped; no runtime execution proof",
    "Depth one only; ignore rules, 512 KiB per file, 2000 eligible files and 16 MiB total source",
    "At most 1000 call sites, 256 KiB combined call expression bytes and 1 MiB JSON result; oversized results error",
    "Partial coverage when analysis reaches its scan budget: 4 million AST visits, 16 importer directories requiring config validation, 32,768 directory entries for import uniqueness, 16,384 candidate edges, 1 MiB of retained caller labels, or 1,024 bytes per caller label",
    "Files are read live and rechecked before publication; concurrent edits can require a retry",
];

struct Function {
    spelling: Span,
    // Most identities borrow their source spelling. Only escaped identifiers
    // need a decoded copy, bounded by the public selection limit first.
    decoded_name: Option<String>,
    span: Span,
    exported: bool,
    supported: bool,
    top_level: bool,
}
impl Function {
    fn has_name(&self, source: &str, name: &str) -> bool {
        self.decoded_name.as_deref() == Some(name) || self.spelling.source_text(source) == name
    }
}
struct File {
    deferred: bool,
    source: String,
    functions: Vec<Function>,
    edges: Vec<Edge>,
    references: Vec<Reference>,
    unresolved_imports: usize,
}
impl File {
    fn unique_destination(&self, declaration: Option<Span>, name: &str) -> Option<&Function> {
        let mut matches = self.functions.iter().filter(|f| {
            f.supported
                && match declaration {
                    Some(span) => f.span == span,
                    None => f.exported && f.has_name(&self.source, name),
                }
        });
        let first = matches.next()?;
        matches.next().is_none().then_some(first)
    }
}

fn sources_current(root: &Path, files: &BTreeMap<PathBuf, File>) -> bool {
    files
        .iter()
        .all(|(path, file)| search::read_source(root, path).as_deref() == Some(&file.source))
}

struct Reference {
    site: Span,
    target: Rc<Target>,
}
struct Edge {
    caller: Caller,
    call: Span,
    role: &'static str,
    target: Option<Rc<Target>>,
}
struct Caller {
    name: String,
    span: Span,
}
#[derive(Clone)]
struct Target {
    reexport: Option<(Rc<Path>, Span)>,
    path: Rc<Path>,
    name: String,
    via_import: bool,
    top_level: bool,
    declaration: Option<Span>,
    import: Option<Span>,
    package: Option<Rc<local_import::PackageTarget>>,
    snapshot_package: Option<Rc<str>>,
}

#[derive(Default)]
struct PackageExportEvidence {
    checked: BTreeMap<*const local_import::PackageTarget, Option<Span>>,
    bindings: HashSet<*const Target>,
}

impl PackageExportEvidence {
    fn span(
        &mut self,
        root: &Path,
        target: &Rc<Target>,
        package: &Rc<local_import::PackageTarget>,
    ) -> Option<Span> {
        // Targets and packages remain alive in the analyzed files for this lookup.
        // Named bindings can share one verified package import.
        let repeated = match self.checked.entry(Rc::as_ptr(package)) {
            Entry::Occupied(entry) => entry.into_mut(),
            Entry::Vacant(entry) => {
                if !package.still_current(root) {
                    return None;
                }
                entry.insert(None)
            }
        };
        Some(if self.bindings.insert(Rc::as_ptr(target)) {
            package.export_span
        } else {
            *repeated.get_or_insert_with(|| package.repeated_export_span())
        })
    }
}

const PACKAGE_IMPORT_LIMIT: usize = 64;
const CONFIG_LIMIT: &str = "caller analysis exceeds importer configuration budget";

struct ScanBudget {
    visits: Option<usize>,
    edges: usize,
    callbacks: callbacks::Candidates,
    label_bytes: usize,
    max_label: usize,
    config_by_directory: BTreeMap<PathBuf, bool>,
    config_directories_left: usize,
    // Owned relative paths, bounded by eligible source paths; reset each query.
    uniqueness_by_path: BTreeMap<PathBuf, bool>,
    directory_entries_left: usize,
    stopped: Option<&'static str>,
    follow_packages: bool,
    incoming_name: Option<String>,
    package_imports: usize,
    impact_package_cutoff: Option<(PathBuf, usize)>,
}

impl ScanBudget {
    fn unique_import(&mut self, root: &Path, path: &Path) -> Result<bool, &'static str> {
        if let Some(&unique) = self.uniqueness_by_path.get(path) {
            return Ok(unique);
        }
        let unique = local_import::check_unique_filename(&root.join(path), || {
            self.directory_entries_left = self
                .directory_entries_left
                .checked_sub(1)
                .ok_or("caller analysis exceeds import directory entry budget")?;
            Ok(())
        })?;
        self.uniqueness_by_path.insert(path.to_owned(), unique);
        Ok(unique)
    }

    fn config_allows(&mut self, root: &Path, importer: &Path) -> Result<bool, &'static str> {
        let Some(directory) = importer.parent() else {
            return Ok(false);
        };
        if let Some(&allowed) = self.config_by_directory.get(directory) {
            return Ok(allowed);
        }
        // Each underlying validation follows at most 16 bounded config files.
        self.config_directories_left = self
            .config_directories_left
            .checked_sub(1)
            .ok_or(CONFIG_LIMIT)?;
        let allowed = local_import::config_allows_lookup(root, importer);
        self.config_by_directory
            .insert(directory.to_owned(), allowed);
        Ok(allowed)
    }

    fn visit(&mut self, count: usize) -> Result<(), &'static str> {
        if let Some(left) = &mut self.visits {
            *left = left
                .checked_sub(count)
                .ok_or("caller analysis exceeds AST visit budget")?;
        }
        Ok(())
    }

    fn retain_edge(&mut self, name: &str) -> Result<(), &'static str> {
        if name.len() > self.max_label {
            return Err("caller label exceeds analysis length limit");
        }
        let edges = self
            .edges
            .checked_sub(1)
            .ok_or("caller analysis exceeds candidate edge budget")?;
        let label_bytes = self
            .label_bytes
            .checked_sub(name.len())
            .ok_or("caller analysis exceeds retained label budget")?;
        // Named edges have priority within the shared candidate cap.
        if self.callbacks.sites.len() > edges {
            self.callbacks.sites.pop();
            self.callbacks.omitted = true;
        }
        self.edges = edges;
        self.label_bytes = label_bytes;
        Ok(())
    }
}

const SOURCE_SUFFIXES: &[&str] = &["js", "jsx", "mjs", "cjs", "ts", "tsx", "mts", "cts"];

fn source_extension(path: &Path) -> bool {
    path.extension()
        .and_then(|ext| ext.to_str())
        .is_some_and(|ext| SOURCE_SUFFIXES.contains(&ext))
}

// JSON source paths must identify the original bytes without lossy replacement.
fn retain_json_paths(paths: &mut Vec<PathBuf>) -> usize {
    let count = paths.len();
    paths.retain(|path| path.to_str().is_some());
    count - paths.len()
}

fn import_candidates(
    base: PathBuf,
    suffixes: &'static [&'static str],
) -> impl Iterator<Item = PathBuf> {
    let explicit = source_extension(&base);
    std::iter::once("")
        .filter(move |_| explicit)
        .chain(suffixes.iter().copied().filter(move |_| !explicit))
        .map(move |ext| {
            let mut path = base.as_os_str().to_owned();
            if !ext.is_empty() {
                path.push(".");
                path.push(ext);
            }
            PathBuf::from(path)
        })
}

fn import_path(
    root: &Path,
    path: &Path,
    specifier: &str,
    paths: &[PathBuf],
) -> Option<(PathBuf, bool, Option<Rc<local_import::PackageTarget>>)> {
    let Some(base) = local_import::target_path(path, specifier) else {
        let package = local_import::package_target(root, path, specifier)?;
        return paths
            .contains(&package.path)
            .then(|| (package.path.clone(), false, Some(Rc::new(package))));
    };
    let eligible = |candidate: &Path| paths.iter().any(|path| path == candidate);
    let absent = |candidate: &Path| {
        root.join(candidate)
            .symlink_metadata()
            .is_err_and(|err| err.kind() == std::io::ErrorKind::NotFound)
    };
    if source_extension(&base) {
        if !local_import::explicit_target_allowed(path, &base, absent) {
            return None;
        }
        let target = local_import::unique_candidate(root, [base], eligible)?;
        return Some((target, false, None));
    }

    // Append rather than replace: "./widget.part" may mean "widget.part.ts".
    let append_suffix = |ext: &str| {
        let mut name = base.as_os_str().to_owned();
        name.push(".");
        name.push(ext);
        PathBuf::from(name)
    };
    if !["d.ts", "d.mts", "d.cts"]
        .iter()
        .all(|ext| absent(&append_suffix(ext)))
    {
        return None;
    }
    let candidates = import_candidates(base, SOURCE_SUFFIXES);
    let target = local_import::unique_candidate(root, candidates, eligible)?;
    Some((target, true, None))
}

#[cfg(test)]
fn analyze(
    root: &Path,
    path: &Path,
    paths: &[PathBuf],
    source: String,
    budget: &mut ScanBudget,
) -> Result<Option<File>, &'static str> {
    analysis::analyze(
        root,
        path,
        paths,
        source,
        budget,
        Demand::Callers { selected: true },
        analysis::ImportMode::Live,
    )
}

mod analysis;
mod callbacks;
pub(crate) mod exclusions;
mod reexports;
mod structure;
use structure::Demand;

fn repository_matches(root: &Path, repo: &str) -> bool {
    if Path::new(repo).is_absolute() {
        return Path::new(repo).canonicalize().ok().as_deref() == Some(root);
    }
    // Read local metadata only; never invoke a remote operation or accept arbitrary repo labels.
    let output = std::process::Command::new("git")
        .args(["-C"])
        .arg(root)
        .args(["config", "--get", "remote.origin.url"])
        .output();
    let Ok(output) = output else {
        return false;
    };
    let Ok(url) = std::str::from_utf8(&output.stdout) else {
        return false;
    };
    let url = url.trim().trim_end_matches(".git");
    !repo.is_empty()
        && repo.split('/').count() == 2
        && (url.strip_prefix("https://github.com/") == Some(repo)
            || url.strip_prefix("git@github.com:") == Some(repo))
}

pub(crate) fn lookup(root: &Path, args: &Value) -> Result<Value, String> {
    lookup_mode_with_budget(root, args, ScanBudget::new(), false, None)
}

pub(crate) fn reference_lookup(
    root: &Path,
    args: &Value,
    session: Option<&mut exclusions::Session>,
) -> Result<Value, String> {
    if !crate::index::enabled() {
        return lookup_mode_with_budget(root, args, ScanBudget::new(), true, None);
    }
    let mut local = exclusions::Session::default();
    let cache = session.unwrap_or(&mut local);
    cache.refresh(root);
    cache.shared_hits = 0;
    let result = lookup_mode_with_budget(root, args, ScanBudget::new(), true, Some(cache));
    if std::env::var_os("ASTROGRAPH_INDEX_STATS").as_deref() == Some(std::ffi::OsStr::new("1")) {
        eprintln!("astrograph references shared_hits={}", cache.shared_hits);
    }
    result
}

impl ScanBudget {
    fn new() -> Self {
        Self {
            visits: Some(4_000_000),
            edges: 16_384,
            label_bytes: 1024 * 1024,
            max_label: 1024,
            config_by_directory: BTreeMap::new(),
            config_directories_left: 16,
            uniqueness_by_path: BTreeMap::new(),
            directory_entries_left: 32_768,
            stopped: None,
            follow_packages: false,
            incoming_name: None,
            callbacks: callbacks::Candidates::default(),
            package_imports: 0,
            impact_package_cutoff: None,
        }
    }
}

#[cfg(test)]
fn lookup_with_budget(root: &Path, args: &Value, budget: ScanBudget) -> Result<Value, String> {
    lookup_mode_with_budget(root, args, budget, false, None)
}

fn exact_selection(suffix: &str) -> Option<(Span, &str)> {
    let (start, tail) = suffix.strip_prefix('@')?.split_once(':')?;
    let (end, source_id) = tail.split_once(':')?;
    let start = start.parse::<u32>().ok()?;
    let end = end.parse::<u32>().ok()?;
    (start < end && source_id.len() == 64 && source_id.bytes().all(|byte| byte.is_ascii_hexdigit()))
        .then(|| (Span::new(start, end), source_id))
}

fn declaration_selection<'a>(
    root: &Path,
    path: &'a Path,
    source: &str,
    name: &str,
    span: Span,
    identities: &mut BTreeMap<&'a Path, String>,
) -> Option<String> {
    let display_path = path.to_str().filter(|path| !path.contains("::"))?;
    let identity = identities
        .entry(path)
        .or_insert_with(|| local_import::source_identity(root, path, source));
    let selection = format!(
        "{display_path}::{name}#function@{}:{}:{identity}",
        span.start, span.end,
    );
    (selection.len() <= 1024).then_some(selection)
}

pub(crate) fn omit_callee_selections(value: &mut Value) -> bool {
    let Some(callees) = value.get_mut("callees").and_then(Value::as_array_mut) else {
        return false;
    };
    let mut omitted = false;
    for callee in callees.iter_mut().filter_map(Value::as_object_mut) {
        omitted |= callee.remove("selection").is_some();
    }
    omitted
}

fn lookup_mode_with_budget(
    root: &Path,
    args: &Value,
    mut budget: ScanBudget,
    references: bool,
    mut session: Option<&mut exclusions::Session>,
) -> Result<Value, String> {
    let fail = |message: &str| Err(message.to_owned());
    let Some(object) = args.as_object() else {
        return fail("expected arguments object");
    };
    if object
        .keys()
        .any(|key| !["repo", "symbol_id", "direction", "depth", "format"].contains(&key.as_str()))
    {
        return fail("unknown caller argument");
    }
    let outgoing = args.get("direction").is_some_and(|v| v == "callees");
    if args
        .get("direction")
        .is_some_and(|v| v != "callers" && v != "callees")
        || args.get("depth").is_some_and(|v| v.as_u64() != Some(1))
        || args.get("format").is_some_and(|v| v != "json")
    {
        return fail("supported scope: direction=callers or callees, depth=1, format=json");
    }
    let Some(repo) = args["repo"].as_str().filter(|s| s.len() <= 4096) else {
        return fail("expected repo");
    };
    if !repository_matches(root, repo) {
        return fail("repo must identify the active checkout");
    }
    let Some(symbol_id) = args["symbol_id"].as_str().filter(|s| s.len() <= 1024) else {
        return fail("expected symbol_id");
    };
    let Some((relative, identifier)) = symbol_id.split_once("::") else {
        return fail("supported symbol_id: relative/path::name#function");
    };
    let Some((name, suffix)) = identifier.rsplit_once("#function") else {
        return fail("supported symbol_id: relative/path::name#function");
    };
    let selection = if suffix.is_empty() {
        None
    } else {
        if !outgoing || references {
            return fail("exact declaration selection is supported only for direction=callees");
        }
        let Some(selection) = exact_selection(suffix) else {
            return fail("invalid declaration selection");
        };
        Some(selection)
    };
    let target_path = Path::new(relative);
    if !target_path
        .components()
        .all(|c| matches!(c, std::path::Component::Normal(_)))
        || name.is_empty()
    {
        return fail("invalid caller selection");
    }
    budget.follow_packages = outgoing
        || references
        || (matches!(
            target_path.extension().and_then(|ext| ext.to_str()),
            Some("ts" | "tsx")
        ) && local_import::PackageTarget::has_workspaces(root));
    if !outgoing && !references {
        budget.incoming_name = Some(name.to_owned());
    }
    let mut paths = walker::discover(root).map_err(|e| format!("discover caller sources: {e}"))?;
    paths.retain(|p| source_extension(p));
    paths.sort();
    if paths.len() > 2000 {
        return fail("caller scope exceeds 2000 eligible files");
    }
    let mut files = BTreeMap::new();
    let mut skipped = Vec::new();
    let unrepresentable_paths = retain_json_paths(&mut paths);
    // Resolve the selection before a later file can consume the shared budget.
    let scan_order = paths
        .iter()
        .filter(|p| *p == target_path)
        .chain(paths.iter().filter(|p| *p != target_path));
    let mut total = 0;
    let mut outgoing_paths = HashSet::new();
    let mut outgoing_sources = BTreeMap::new();
    let mut reexports = BTreeMap::new();
    let mut reference_name: Option<String> = None;
    // A consumer can sort before its barrel. Resolve forwarding names from
    // the same bounded snapshots that will supply all reference endpoints.
    let mut reference_sources = BTreeMap::new();
    let mut hop_limit = None;
    let mut hops = reexports::Hops::default();
    if references {
        for path in &paths {
            if let Some(source) = search::read_source(root, path) {
                total += source.len();
                if total > 16 * 1024 * 1024 {
                    return fail("caller scope exceeds 16 MiB of source");
                }
                reference_sources.insert(path.clone(), source);
            }
        }
        (hops, hop_limit) = reexports::Hops::references(
            root,
            &reference_sources,
            target_path,
            name,
            &mut budget,
            session.as_deref_mut(),
        );
    }
    for path in scan_order {
        if outgoing && path != target_path && !outgoing_paths.contains(path.as_path()) {
            continue;
        }
        let source = if references {
            reference_sources.remove(path)
        } else {
            outgoing_sources
                .remove(path)
                .or_else(|| search::read_source(root, path))
        };
        let Some(source) = source else {
            skipped.push(path.clone());
            continue;
        };
        if path == target_path
            && let Some((_, identity)) = selection
            && identity != local_import::source_identity(root, target_path, &source)
        {
            return fail("stale declaration selection; reopen current source evidence");
        }
        if !references {
            total += source.len();
        }
        if total > 16 * 1024 * 1024 {
            return fail("caller scope exceeds 16 MiB of source");
        }
        let demand = if references {
            Demand::References(
                target_path,
                reference_name.as_deref().unwrap_or(name),
                &hops,
            )
        } else if !outgoing {
            Demand::Callers {
                selected: path == target_path,
            }
        } else if path == target_path {
            Demand::Calls
        } else {
            Demand::Destination
        };
        match analysis::scan(
            root,
            path,
            &paths,
            (source, None),
            &mut budget,
            (demand, analysis::ImportMode::Live),
            session.as_deref_mut(),
        ) {
            Ok(Some(file)) => {
                if (references || budget.incoming_name.is_some()) && path == target_path {
                    reference_name = file
                        .functions
                        .iter()
                        .find(|function| function.has_name(&file.source, name))
                        .and_then(|function| function.decoded_name.clone());
                    if !references && reference_name.is_some() {
                        budget.incoming_name = reference_name.take();
                    }
                }
                if outgoing && path == target_path {
                    let mut matches = file.functions.iter().filter(|function| {
                        function.has_name(&file.source, name)
                            && selection.is_none_or(|(span, _)| function.span == span)
                    });
                    if let (Some(selected), None) = (matches.next(), matches.next()) {
                        let mut trees = BTreeMap::new();
                        for edge in file
                            .edges
                            .iter()
                            .filter(|edge| edge.caller.span == selected.span)
                        {
                            let Some(target) = &edge.target else {
                                continue;
                            };
                            outgoing_paths.insert(Rc::clone(&target.path));
                            let module = target.path.as_ref();
                            if !target.via_import
                                || target.package.is_some()
                                || !matches!(
                                    module.extension().and_then(|ext| ext.to_str()),
                                    Some("ts" | "tsx")
                                )
                            {
                                continue;
                            }
                            let key = (Rc::clone(&target.path), target.name.clone());
                            if module == target_path {
                                reexports.insert(key, Err(()));
                                continue;
                            }
                            if reexports.contains_key(&key) {
                                continue;
                            }
                            if let std::collections::btree_map::Entry::Vacant(slot) =
                                trees.entry(module.to_owned())
                            {
                                let Some(source) = search::read_source(root, module) else {
                                    continue;
                                };
                                if let Err(reason) = budget.visit(source.len()) {
                                    budget.stopped = Some(reason);
                                    break;
                                }
                                let tree = local_import::import_tree(module, &source).ok();
                                outgoing_sources.insert(module.to_owned(), source);
                                slot.insert(tree);
                            }
                            let result = trees
                                .get(module)
                                .and_then(Option::as_ref)
                                .ok_or(())
                                .and_then(|tree| {
                                    local_import::named_reexport(
                                        root,
                                        module,
                                        &outgoing_sources[module],
                                        tree,
                                        &target.name,
                                        |candidate| paths.iter().any(|p| p == candidate),
                                        |candidate| match budget.unique_import(root, candidate) {
                                            Ok(unique) => unique,
                                            Err(reason) => {
                                                budget.stopped = Some(reason);
                                                false
                                            }
                                        },
                                    )
                                })
                                .and_then(|route| {
                                    if route.as_ref().is_some_and(|hop| hop.path == target_path) {
                                        Err(())
                                    } else {
                                        Ok(route)
                                    }
                                });
                            if let Ok(Some(hop)) = &result {
                                outgoing_paths.insert(Rc::from(hop.path.as_path()));
                            }
                            reexports.insert(key, result);
                        }
                    }
                }
                files.insert(path.clone(), file);
            }
            Ok(None) => skipped.push(path.clone()),
            // A new directory cannot be verified after exhaustion, but other
            // files may still use already validated importer configurations.
            Err(CONFIG_LIMIT) if references && path != target_path => {
                hop_limit = Some(CONFIG_LIMIT);
                skipped.push(path.clone());
            }
            Err(reason) => budget.stopped = Some(reason),
        }
        if budget.stopped.is_some() {
            break;
        }
    }
    budget.stopped = budget.stopped.or(hop_limit);
    let Some(target_file) = files.get(target_path) else {
        return fail(
            budget
                .stopped
                .unwrap_or("selected source is ineligible, unreadable or invalid JS/TS"),
        );
    };
    let selected: Vec<_> = target_file
        .functions
        .iter()
        .filter(|function| {
            function.has_name(&target_file.source, name)
                && selection.is_none_or(|(span, _)| function.span == span)
        })
        .collect();
    let [target] = selected.as_slice() else {
        return fail("selected function is absent or ambiguous");
    };
    let target_name = target
        .decoded_name
        .as_deref()
        .unwrap_or_else(|| target.spelling.source_text(&target_file.source));
    if references && !target.supported {
        return fail("selected function binding is unresolved");
    }
    if references {
        let unresolved_import_files: Vec<_> = files
            .iter()
            .filter(|(_, file)| file.unresolved_imports > 0)
            .map(|(path, _)| path)
            .collect();
        let mut rows = Vec::new();
        let mut bytes = 0;
        let mut truncated = false;
        let mut package_evidence = PackageExportEvidence::default();
        'files: for (path, file) in &files {
            for reference in &file.references {
                let destination = &reference.target;
                if destination.path.as_ref() != target_path
                    || destination.name != target_name
                    || (destination.via_import && !target.exported)
                    || destination
                        .declaration
                        .is_some_and(|span| span != target.span)
                {
                    continue;
                }
                let mut row = json!({
                    "site": local_import::endpoint(path, &file.source, reference.site),
                    "kind": if destination.via_import { "imported" } else { "local" },
                });
                // Bound copying of import statements before constructing a row.
                if let Some(span) = destination.import {
                    if span.size() as usize > 256 * 1024 {
                        truncated = true;
                        break 'files;
                    }
                    row["import"] = local_import::endpoint(path, &file.source, span);
                }
                if let Some((module, span)) = &destination.reexport {
                    let Some(intermediate) = files.get(module.as_ref()) else {
                        continue;
                    };
                    if span.size() as usize > 256 * 1024 {
                        truncated = true;
                        break 'files;
                    }
                    row["reexport"] = local_import::endpoint(module, &intermediate.source, *span);
                }
                if let Some(package) = &destination.package {
                    let Some(span) = package_evidence.span(root, destination, package) else {
                        return fail("package export changed during reference lookup; retry");
                    };
                    row["package_export"] = package.evidence(span);
                }
                bytes += crate::response::outline_row_bytes(&row, true) + 1;
                if rows.len() >= 1000 || bytes > 512 * 1024 {
                    truncated = true;
                    break 'files;
                }
                rows.push(row);
            }
        }
        if !sources_current(root, &files) {
            return fail("source changed during reference lookup; retry");
        }
        return Ok(json!({
            "status": "resolved", "symbol": {"id": symbol_id, "name": name, "file": target_path},
            "source": local_import::endpoint(target_path, &target_file.source, target.span),
            "reference_count": rows.len(), "references": rows,
            "coverage": if truncated || budget.stopped.is_some() || !skipped.is_empty() || unrepresentable_paths > 0 || !unresolved_import_files.is_empty() { "partial" } else { "supported_subset" },
            "coverage_reason": budget.stopped,
            "references_omitted": truncated,
            "unresolved_import_files": unresolved_import_files,
            "skipped_files": skipped, "skipped_non_utf8_paths": unrepresentable_paths,
            "limits": crate::semantic_references::LIMITS,
        }));
    }
    if outgoing {
        let mut callees = Vec::new();
        let mut package_evidence = PackageExportEvidence::default();
        let mut destination_identities = BTreeMap::new();
        let mut terminal_trees = BTreeMap::new();
        let mut site_bytes = 0;
        for edge in &target_file.edges {
            if edge.caller.span != target.span {
                continue;
            }
            site_bytes += (edge.call.end - edge.call.start) as usize;
            if callees.len() >= 1000 || site_bytes > 256 * 1024 {
                return fail(
                    "callee output exceeds 1000 call sites or 256 KiB call expression bytes",
                );
            }
            let mut row = json!({
                "call_site": local_import::endpoint(target_path, &target_file.source, edge.call),
                "status": "unresolved",
                "reason": "unsupported call or unresolved binding",
            });
            if let Some(destination) = &edge.target {
                row["reason"] = json!("destination is unavailable, unsupported or ambiguous");
                let module = destination.path.as_ref();
                let route =
                    reexports.get(&(Rc::clone(&destination.path), destination.name.clone()));
                let (final_path, final_name, hop) = match route {
                    Some(Err(())) => {
                        callees.push(row);
                        continue;
                    }
                    Some(Ok(Some(hop))) => (hop.path.as_path(), hop.name.as_str(), Some(hop)),
                    _ => (module, destination.name.as_str(), None),
                };
                if let Some(file) = files.get(final_path) {
                    let intermediate = if let Some(hop) = hop {
                        let tree = terminal_trees.entry(final_path).or_insert_with(|| {
                            local_import::import_tree(final_path, &file.source).ok()
                        });
                        let evidence = files.get(module).filter(|_| {
                            tree.as_ref().is_some_and(|tree| {
                                local_import::is_direct_reexport_destination(
                                    tree,
                                    &file.source,
                                    &hop.name,
                                )
                            })
                        });
                        let Some(intermediate) = evidence else {
                            callees.push(row);
                            continue;
                        };
                        Some(local_import::endpoint(
                            module,
                            &intermediate.source,
                            hop.span,
                        ))
                    } else {
                        None
                    };
                    if let Some(function) =
                        file.unique_destination(destination.declaration, final_name)
                    {
                        row["status"] = json!("resolved");
                        row.as_object_mut()
                            .expect("row is an object")
                            .remove("reason");
                        row["destination"] =
                            local_import::endpoint(final_path, &file.source, function.span);
                        let selected_name = function
                            .decoded_name
                            .as_deref()
                            .unwrap_or_else(|| function.spelling.source_text(&file.source));
                        if let Some(selection) = declaration_selection(
                            root,
                            final_path,
                            &file.source,
                            selected_name,
                            function.span,
                            &mut destination_identities,
                        ) {
                            row["selection"] = json!(selection);
                        }
                        if let Some(package) = &destination.package {
                            let Some(span) = package_evidence.span(root, destination, package)
                            else {
                                return fail("package export changed during callee lookup; retry");
                            };
                            site_bytes += span.size() as usize;
                            if site_bytes > 256 * 1024 {
                                return fail(
                                    "callee output exceeds 256 KiB call and package evidence",
                                );
                            }
                            row["package_export"] = package.evidence(span);
                        }
                        if let Some(intermediate) = intermediate {
                            row["reexport"] = intermediate;
                        }
                    }
                }
            }
            callees.push(row);
        }
        if !sources_current(root, &files) {
            return fail("source changed during callee lookup; retry");
        }
        let mut value = json!({
            "symbol": {"id": symbol_id, "name": name, "file": target_path},
            "source": local_import::endpoint(target_path, &target_file.source, target.span),
            "repo": repo, "direction": "callees", "depth": 1, "depth_reached": 1,
            "call_count": callees.len(), "callees": callees,
            "coverage": "supported_subset", "limits": LIMITS, "skipped_files": skipped,
        });
        if let Some(reason) = budget.stopped {
            value["coverage"] = json!("partial");
            value["coverage_reason"] = json!(reason);
        }
        if unrepresentable_paths > 0 {
            value["skipped_non_utf8_paths"] = json!(unrepresentable_paths);
        }
        if value.to_string().len() > 1024 * 1024
            && (!omit_callee_selections(&mut value) || value.to_string().len() > 1024 * 1024)
        {
            return fail("callee JSON result exceeds 1 MiB");
        }
        return Ok(value);
    }
    let mut package_evidence = PackageExportEvidence::default();
    let mut callers = BTreeMap::<(PathBuf, u32), Value>::new();
    let mut site_count = 0;
    let mut site_bytes = 0;
    for (path, file) in &files {
        for edge in &file.edges {
            let Some(destination) = &edge.target else {
                continue;
            };
            if destination.path.as_ref() != target_path
                || destination.name != target_name
                || (destination.via_import && !target.exported)
                || destination
                    .declaration
                    .is_some_and(|span| span != target.span)
            {
                continue;
            }
            site_count += 1;
            site_bytes += (edge.call.end - edge.call.start) as usize;
            if site_count > 1000 || site_bytes > 256 * 1024 {
                return fail(
                    "caller output exceeds 1000 call sites or 256 KiB call expression bytes",
                );
            }
            let mut site = local_import::endpoint(path, &file.source, edge.call);
            if let Some(package) = &destination.package {
                let Some(span) = package_evidence.span(root, destination, package) else {
                    return fail("package export changed during caller lookup; retry");
                };
                site_bytes += span.size() as usize;
                if site_bytes > 256 * 1024 {
                    return fail("caller output exceeds 256 KiB call and package evidence");
                }
                site["package_export"] = package.evidence(span);
            }
            let caller = callers.entry((path.clone(), edge.caller.span.start)).or_insert_with(|| {
                json!({"id":format!("{}::{}#function",path.display(),edge.caller.name),
                    "name":edge.caller.name,"file":path,"line":file.source[..edge.caller.span.start as usize].bytes().filter(|b| *b == b'\n').count() + 1,
                    "call_lines":[],"call_sites":[],"target":symbol_id})
            });
            let line = site["start_line"].clone();
            if let Some(lines) = caller["call_lines"].as_array_mut()
                && !lines.contains(&line)
            {
                lines.push(line);
            }
            if let Some(sites) = caller["call_sites"].as_array_mut() {
                sites.push(site);
            }
        }
    }
    let sites = callbacks::collect(
        root,
        &files,
        target_path,
        target,
        &mut budget,
        site_count,
        site_bytes,
    )?;
    if !sources_current(root, &files) {
        return fail("source changed during caller lookup; retry");
    }
    let callers: Vec<_> = callers.into_values().collect();
    let mut value = json!({"symbol":{"id":symbol_id,"name":name,"file":target_path,
        "line":local_import::endpoint(target_path, &target_file.source, target.span)["start_line"]},
        "repo":repo,"direction":"callers","depth":1,"depth_reached":1,"caller_count":callers.len(),"direct_caller_count":callers.len(),"callers":callers,
        "call_lines_basis":"resolved_binding","coverage":"supported_subset","limits":LIMITS,
        "skipped_files":skipped});
    if let Some(reason) = budget.stopped {
        value["coverage"] = json!("partial");
        value["coverage_reason"] = json!(reason);
    }
    if unrepresentable_paths > 0 {
        value["skipped_non_utf8_paths"] = json!(unrepresentable_paths);
    }
    sites.add_to_hierarchy(&mut value)?;
    Ok(value)
}

#[cfg(all(test, unix))]
mod tests {
    use super::*;
    use std::{ffi::OsString, os::unix::ffi::OsStringExt};

    #[test]
    fn explicit_relative_symlink_is_not_a_destination() -> std::io::Result<()> {
        let fixture = tempfile::tempdir()?;
        let root = fixture.path();
        std::os::unix::fs::symlink("missing.ts", root.join("link.ts"))?;
        // Simulate an eligible file replaced by a link after discovery.
        let result = import_path(
            root,
            Path::new("entry.ts"),
            "./link.ts",
            &["link.ts".into()],
        );
        fixture.close()?;
        assert!(result.is_none());
        Ok(())
    }

    #[test]
    fn copy_only_selectable_escaped_declaration_names() -> Result<(), &'static str> {
        let mut budget = ScanBudget {
            visits: Some(1000),
            edges: 1,
            label_bytes: 1024,
            max_label: 1024,
            config_by_directory: BTreeMap::new(),
            config_directories_left: 16,
            uniqueness_by_path: BTreeMap::new(),
            directory_entries_left: 32_768,
            stopped: None,
            follow_packages: false,
            incoming_name: None,
            callbacks: callbacks::Candidates::default(),
            package_imports: 0,
            impact_package_cutoff: None,
        };
        let source = format!(
            "function plain() {{}} function {}() {{}} function {}() {{}}",
            r"\u0061".repeat(1024),
            r"\u0062".repeat(1025),
        );
        let file = analyze(
            Path::new("/unused"),
            Path::new("a.ts"),
            &[],
            source,
            &mut budget,
        )?
        .ok_or("fixture must parse")?;
        assert_eq!(file.functions.len(), 3);
        assert!(file.functions[0].decoded_name.is_none());
        assert_eq!(
            file.functions[1].decoded_name.as_deref(),
            Some("a".repeat(1024).as_str())
        );
        assert!(file.functions[2].decoded_name.is_none());
        assert!(budget.stopped.is_none());
        Ok(())
    }

    #[test]
    fn retain_only_budgeted_edges_and_share_binding_identity() -> Result<(), &'static str> {
        let mut budget = ScanBudget {
            visits: Some(1000),
            edges: 2,
            label_bytes: 6,
            max_label: 3,
            config_by_directory: BTreeMap::new(),
            config_directories_left: 16,
            uniqueness_by_path: BTreeMap::new(),
            directory_entries_left: 32_768,
            stopped: None,
            follow_packages: false,
            incoming_name: None,
            callbacks: callbacks::Candidates::default(),
            package_imports: 0,
            impact_package_cutoff: None,
        };
        let file = analyze(
            Path::new("/unused"),
            Path::new("a.ts"),
            &[],
            "function hit() {} function one() { hit(); hit(); hit(); }".to_owned(),
            &mut budget,
        )?
        .ok_or("fixture must parse")?;
        assert_eq!(file.edges.len(), 2);
        assert_eq!(budget.edges, 0);
        assert_eq!(budget.label_bytes, 0);
        assert!(Rc::ptr_eq(
            file.edges[0].target.as_ref().unwrap(),
            file.edges[1].target.as_ref().unwrap()
        ));
        assert_eq!(
            budget.stopped,
            Some("caller analysis exceeds candidate edge budget")
        );
        assert_eq!(
            file.edges
                .iter()
                .map(|edge| edge.caller.name.len())
                .sum::<usize>(),
            6
        );
        // A rejected edge reserves nothing and never causes an oversized copy.
        budget.edges = 1;
        assert!(budget.retain_edge("four").is_err());
        assert_eq!(budget.edges, 1);
        assert!(budget.retain_edge("one").is_err());
        assert_eq!(budget.edges, 1);
        Ok(())
    }

    #[test]
    fn shared_relationship_work_follows_the_requested_direction()
    -> Result<(), Box<dyn std::error::Error>> {
        let fixture = tempfile::tempdir()?;
        let root = fixture.path().canonicalize()?;
        std::fs::write(root.join("target.ts"), "export function chosen() {}\n")?;
        std::fs::write(
            root.join("z-use.ts"),
            "import { chosen } from './target'\nexport function use() { chosen() }\n",
        )?;
        let data = (0..100)
            .map(|i| format!("const x{i}={i};\n"))
            .collect::<String>();
        std::fs::write(root.join("a.ts"), &data)?;
        let target = json!({"repo": root, "symbol_id":"target.ts::chosen#function"});
        // Enough to check the data module twice, but not to build unrelated
        // bindings and scan its call sites as well.
        for (references, count) in [(false, "caller_count"), (true, "reference_count")] {
            let budget = ScanBudget {
                visits: Some(1050),
                ..ScanBudget::new()
            };
            let result = lookup_mode_with_budget(&root, &target, budget, references, None)?;
            assert_eq!(result["coverage"], "supported_subset", "{result}");
            assert_eq!(result[count], 1);
        }
        // Only use()'s call belongs in this one-edge query. Calls in the
        // destination's other functions cannot spend that edge budget.
        std::fs::write(
            root.join("target.ts"),
            "export function chosen() {}\nfunction unrelated() { chosen(); chosen() }\n",
        )?;
        let args = json!({"repo":root,"symbol_id":"z-use.ts::use#function","direction":"callees"});
        let result = lookup_with_budget(
            &root,
            &args,
            ScanBudget {
                edges: 1,
                ..ScanBudget::new()
            },
        )?;
        assert_eq!(result["coverage"], "supported_subset", "{result}");
        assert_eq!(
            result["callees"][0]["destination"]["excerpt"],
            "function chosen() {}"
        );
        fixture.close()?;
        Ok(())
    }

    #[test]
    fn small_scan_budgets_are_shared_across_files() -> Result<(), Box<dyn std::error::Error>> {
        let fixture = tempfile::tempdir()?;
        let root = fixture.path().canonicalize()?;
        let source = "export function hit() {}\nfunction one() { hit(); }\n";
        std::fs::write(root.join("z.ts"), source)?;
        std::fs::write(
            root.join("a.ts"),
            "import { hit } from './z.ts';\nfunction two() { hit(); }\n",
        )?;
        let args = json!({"repo": root, "symbol_id":"z.ts::hit#function"});
        let budget = || ScanBudget {
            visits: Some(1000),
            edges: 10,
            label_bytes: 20,
            max_label: 3,
            config_by_directory: BTreeMap::new(),
            config_directories_left: 16,
            uniqueness_by_path: BTreeMap::new(),
            directory_entries_left: 32_768,
            stopped: None,
            follow_packages: false,
            incoming_name: None,
            callbacks: callbacks::Candidates::default(),
            package_imports: 0,
            impact_package_cutoff: None,
        };
        let complete = lookup_with_budget(&root, &args, budget())?;
        assert_eq!(complete["coverage"], "supported_subset");
        assert_eq!(complete["caller_count"], 2);
        let outgoing_source = root.join("outgoing.ts");
        std::fs::write(
            &outgoing_source,
            "function hit() {}\nfunction one() { hit(); hit(); }\n",
        )?;
        let outgoing = lookup_with_budget(
            &root,
            &json!({"repo": root, "symbol_id":"outgoing.ts::one#function", "direction":"callees"}),
            ScanBudget {
                edges: 1,
                ..budget()
            },
        )?;
        std::fs::remove_file(outgoing_source)?;
        assert_eq!(outgoing["coverage"], "partial");
        assert_eq!(outgoing["callees"][0]["status"], "resolved");
        assert_eq!(outgoing["callees"][0]["call_site"]["excerpt"], "hit()");
        assert_eq!(
            outgoing["callees"][0]["destination"]["excerpt"],
            "function hit() {}"
        );
        // Measure the exact cost of the selected file using the same tiny tree.
        let mut measured = budget();
        let file = analyze(
            &root,
            Path::new("z.ts"),
            &[],
            source.to_owned(),
            &mut measured,
        )?;
        assert!(file.is_some());
        for (limit, expected, count) in [
            (
                ScanBudget {
                    edges: 1,
                    ..budget()
                },
                "caller analysis exceeds candidate edge budget",
                1,
            ),
            (
                ScanBudget {
                    label_bytes: 3,
                    ..budget()
                },
                "caller analysis exceeds retained label budget",
                1,
            ),
            (
                ScanBudget {
                    max_label: 2,
                    ..budget()
                },
                "caller label exceeds analysis length limit",
                0,
            ),
            (
                ScanBudget {
                    visits: Some(1000 - measured.visits.unwrap()),
                    ..budget()
                },
                "caller analysis exceeds AST visit budget",
                1,
            ),
        ] {
            let partial = lookup_with_budget(&root, &args, limit)?;
            assert_eq!(partial["coverage"], "partial");
            assert_eq!(partial["coverage_reason"], expected);
            assert_eq!(partial["caller_count"], count);
            if count == 1 {
                assert_eq!(partial["callers"][0]["name"], "one");
                assert_eq!(partial["callers"][0]["call_sites"][0]["excerpt"], "hit()");
            }
        }
        assert_eq!(lookup(&root, &args)?["caller_count"], 2);
        fixture.close()?;
        Ok(())
    }

    #[test]
    fn config_budget_charges_each_importer_directory_once() -> Result<(), Box<dyn std::error::Error>>
    {
        let fixture = tempfile::tempdir()?;
        let root = fixture.path().canonicalize()?;
        std::fs::create_dir(root.join("child"))?;
        std::fs::write(root.join("z.ts"), "export function hit() {}\n")?;
        std::fs::write(
            root.join("a.ts"),
            "import { hit } from './z.ts';\nfunction one() { hit(); }\n",
        )?;
        std::fs::write(
            root.join("b.ts"),
            "import { hit } from './z.ts';\nfunction two() { hit(); }\n",
        )?;
        std::fs::write(
            root.join("child/c.ts"),
            "import { hit } from '../z.ts';\nfunction three() { hit(); }\n",
        )?;
        let args = json!({"repo": root, "symbol_id":"z.ts::hit#function"});
        let partial = lookup_with_budget(
            &root,
            &args,
            ScanBudget {
                visits: Some(1000),
                edges: 10,
                label_bytes: 32,
                max_label: 16,
                config_by_directory: BTreeMap::new(),
                config_directories_left: 1,
                uniqueness_by_path: BTreeMap::new(),
                directory_entries_left: 32_768,
                stopped: None,
                follow_packages: false,
                incoming_name: None,
                callbacks: callbacks::Candidates::default(),
                package_imports: 0,
                impact_package_cutoff: None,
            },
        )?;
        assert_eq!(partial["coverage"], "partial");
        assert_eq!(
            partial["coverage_reason"],
            "caller analysis exceeds importer configuration budget"
        );
        assert_eq!(partial["caller_count"], 2);
        assert_eq!(lookup(&root, &args)?["caller_count"], 3);
        fixture.close()?;
        Ok(())
    }

    #[test]
    fn count_unrepresentable_source_paths_before_analysis() {
        let invalid = PathBuf::from(OsString::from_vec(b"bad-\xff.ts".to_vec()));
        assert!(source_extension(&invalid));
        let valid = PathBuf::from("valid.ts");
        let mut paths = vec![invalid, valid.clone()];
        assert_eq!(retain_json_paths(&mut paths), 1);
        assert_eq!(paths, [valid]);
    }
}
#[test]
fn extensionless_checks_share_a_directory_budget() -> Result<(), Box<dyn std::error::Error>> {
    let fixture = tempfile::tempdir()?;
    let root = fixture.path().canonicalize()?;
    let result = (|| {
        std::fs::create_dir(root.join("a"))?;
        std::fs::write(root.join("a/hit.ts"), "export function hit() {}")?;
        std::fs::write(root.join("a/other.ts"), "export function other() {}")?;
        std::fs::write(root.join("a/notes.txt"), "not a source file")?;
        for name in ["first", "second"] {
            std::fs::write(
                root.join(format!("{name}.ts")),
                format!("import {{ hit }} from './a/hit'; function {name}() {{ hit(); }}"),
            )?;
        }
        std::fs::write(
            root.join("third.ts"),
            "import { other } from './a/other'; function third() { other(); }",
        )?;
        let args = json!({"repo": root, "symbol_id":"a/hit.ts::hit#function"});
        let budget = |directory_entries_left| ScanBudget {
            visits: Some(1000),
            edges: 10,
            label_bytes: 64,
            max_label: 16,
            config_by_directory: BTreeMap::new(),
            config_directories_left: 16,
            uniqueness_by_path: BTreeMap::new(),
            directory_entries_left,
            stopped: None,
            follow_packages: false,
            incoming_name: None,
            callbacks: callbacks::Candidates::default(),
            package_imports: 0,
            impact_package_cutoff: None,
        };
        // Charge every entry once for this destination, including the ignored
        // non-source entry, and retain only completed uniqueness decisions.
        let mut accounting = budget(3);
        assert!(accounting.unique_import(&root, Path::new("a/hit.ts"))?);
        assert_eq!(accounting.directory_entries_left, 0);
        assert_eq!(accounting.uniqueness_by_path.len(), 1);
        assert!(accounting.unique_import(&root, Path::new("a/hit.ts"))?);
        assert_eq!(accounting.directory_entries_left, 0);
        assert_eq!(
            accounting.unique_import(&root, Path::new("a/other.ts")),
            Err("caller analysis exceeds import directory entry budget")
        );
        assert_eq!(accounting.uniqueness_by_path.len(), 1);
        let partial = lookup_with_budget(&root, &args, budget(3))?;
        assert_eq!(partial["coverage"], "partial");
        assert_eq!(
            partial["coverage_reason"],
            "caller analysis exceeds import directory entry budget"
        );
        assert_eq!(partial["caller_count"], 2);
        let complete = lookup_with_budget(&root, &args, budget(6))?;
        assert_eq!(complete["coverage"], "supported_subset");
        assert_eq!(complete["caller_count"], 2);
        std::fs::write(root.join("a/hit.json"), "{}")?;
        let refreshed = lookup_with_budget(&root, &args, budget(20))?;
        assert_eq!(refreshed["coverage"], "supported_subset");
        assert_eq!(refreshed["caller_count"], 0);
        Ok(())
    })();
    fixture.close()?;
    result
}
