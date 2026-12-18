//! Bounded, live-source direct callers and callees.
use crate::{local_import, search, source_range::ByteSpan as Span, walker};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, HashSet, btree_map::Entry},
    path::{Path, PathBuf},
    rc::Rc,
};

pub(crate) mod changes;
pub(crate) mod coverage;
#[path = "verified_call_path.rs"]
pub(crate) mod verified_call_path;

const LIMITS: &[&str] = &[
    "Unwritten JS/TS named function bindings (excluding shared parameters with mapped arguments); named callers, separate anonymous invocation sites, direct identifier calls and immutable const aliases only (up to 32 alias propagation rounds)",
    "Direct relative named imports of directly exported functions; verified literal local workspace exports; callees can follow one explicit relative TypeScript named re-export; no default or namespace imports",
    "Deferred instance-field values have no supported named caller; namespace members are not module exports; explicit JS imports from TypeScript with competing typed sources and extensionless imports with competing declaration files are unresolved",
    "No member, dynamic, callback or CommonJS dispatch; eval/with-containing files are skipped; no runtime execution proof",
    "Depth one only; ignore rules, 512 KiB per file, 2000 eligible files and 16 MiB total source",
    "At most 1000 call sites, 256 KiB combined call expression bytes and 1 MiB JSON result; oversized results error",
    "Partial coverage when analysis reaches its scan budget: 16 million AST visits, 16 importer directories requiring config validation, 32,768 directory entries for import uniqueness, 16,384 candidate edges, 1 MiB of retained caller labels, or 1,024 bytes per caller label",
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
mod results;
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
    lookup_mode_with_budget(root, args, ScanBudget::public(), false, None)
}

pub(crate) fn reference_lookup(
    root: &Path,
    args: &Value,
    session: Option<&mut exclusions::Session>,
) -> Result<Value, String> {
    if !crate::index::enabled() {
        return lookup_mode_with_budget(root, args, ScanBudget::public(), true, None);
    }
    let mut local = exclusions::Session::default();
    let cache = session.unwrap_or(&mut local);
    cache.refresh(root);
    cache.shared_hits = 0;
    let result = lookup_mode_with_budget(root, args, ScanBudget::public(), true, Some(cache));
    if std::env::var_os("ASTROGRAPH_INDEX_STATS").as_deref() == Some(std::ffi::OsStr::new("1")) {
        eprintln!("astrograph references shared_hits={}", cache.shared_hits);
    }
    result
}

impl ScanBudget {
    fn public() -> Self {
        Self {
            visits: Some(16_000_000),
            ..Self::new()
        }
    }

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

#[derive(Clone, Copy, PartialEq, Eq)]
enum LookupMode {
    Callers,
    Callees,
    References,
}

struct LookupRequest<'a> {
    repo: &'a str,
    symbol_id: &'a str,
    name: &'a str,
    target_path: &'a Path,
    selection: Option<(Span, &'a str)>,
    mode: LookupMode,
}

fn parse_lookup_request<'a>(
    root: &Path,
    args: &'a Value,
    references: bool,
) -> Result<LookupRequest<'a>, String> {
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
    let mode = if references {
        LookupMode::References
    } else if outgoing {
        LookupMode::Callees
    } else {
        LookupMode::Callers
    };
    Ok(LookupRequest {
        repo,
        symbol_id,
        name,
        target_path,
        selection,
        mode,
    })
}

impl LookupRequest<'_> {
    // An exact selection narrows the name match. Never choose between duplicates.
    fn unique_function<'a>(&self, file: &'a File) -> Option<&'a Function> {
        let mut matches = file.functions.iter().filter(|function| {
            function.has_name(&file.source, self.name)
                && self.selection.is_none_or(|(span, _)| function.span == span)
        });
        let first = matches.next()?;
        matches.next().is_none().then_some(first)
    }
}

const MAX_CALLEE_SITES: usize = 1000;

struct LookupScan {
    terminal_trees: BTreeMap<PathBuf, tree_sitter::Tree>,
    files: BTreeMap<PathBuf, File>,
    skipped: Vec<PathBuf>,
    unrepresentable_paths: usize,
    reexports: BTreeMap<(Rc<Path>, String), Result<Option<local_import::NamedReexport>, ()>>,
}

fn scan_lookup(
    root: &Path,
    request: &LookupRequest<'_>,
    budget: &mut ScanBudget,
    mut session: Option<&mut exclusions::Session>,
) -> Result<LookupScan, String> {
    let fail = |message: &str| Err(message.to_owned());
    let LookupRequest {
        target_path,
        name,
        selection,
        mode,
        ..
    } = *request;
    let outgoing = mode == LookupMode::Callees;
    let references = mode == LookupMode::References;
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
    let mut scope_limit =
        (paths.len() > 2000).then_some("caller scope exceeds 2000 eligible files");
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
    let mut trees = BTreeMap::new();
    let mut terminals = HashSet::new();
    let mut terminal_trees = BTreeMap::new();
    let mut reexports = BTreeMap::new();
    let mut reference_name: Option<String> = None;
    // A consumer can sort before its barrel. Resolve forwarding names from
    // the same bounded snapshots that will supply all reference endpoints.
    let mut reference_sources = BTreeMap::new();
    let mut hop_limit = None;
    let mut hops = reexports::Hops::default();
    let file_limit = scope_limit.is_some();
    let mut source_cutoff = None;
    if references && !file_limit {
        for path in scan_order.clone() {
            if let Some(source) = search::read_source(root, path) {
                if total + source.len() > 16 * 1024 * 1024 {
                    scope_limit = Some("caller scope exceeds 16 MiB of source");
                    source_cutoff = Some(path);
                    break;
                }
                total += source.len();
                reference_sources.insert(path.clone(), source);
            }
        }
        (hops, hop_limit) = reexports::Hops::references(
            root,
            &reference_sources,
            target_path,
            name,
            budget,
            session.as_deref_mut(),
        );
    }
    for path in scan_order {
        if (file_limit && path != target_path) || Some(path) == source_cutoff {
            break;
        }
        if outgoing && path != target_path && !outgoing_paths.contains(path.as_path()) {
            continue;
        }
        let source = if references && !file_limit {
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
        if !references || file_limit {
            total += source.len();
        }
        if total > 16 * 1024 * 1024 {
            scope_limit = Some("caller scope exceeds 16 MiB of source");
            break;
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
        // A forwarding module can also be another edge's destination.
        // Share its tree with analysis. Keep terminal checks behind output limits.
        let terminal = terminals.contains(path);
        let checked = trees.remove(path).unwrap_or_else(|| {
            if terminal {
                local_import::import_tree(path, &source).ok()
            } else {
                None
            }
        });
        let retained = terminal.then(|| checked.clone()).flatten();
        match analysis::scan(
            root,
            path,
            &paths,
            (source, checked),
            budget,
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
                if outgoing
                    && !file_limit
                    && path == target_path
                    && let Some(selected) = request.unique_function(&file)
                {
                    for (site, edge) in file
                        .edges
                        .iter()
                        .filter(|edge| edge.caller.span == selected.span)
                        .enumerate()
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
                            if site < MAX_CALLEE_SITES {
                                terminals.insert(hop.path.clone());
                            }
                        }
                        reexports.insert(key, result);
                    }
                }
                if let Some(tree) = retained {
                    terminal_trees.insert(path.clone(), tree);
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
    budget.stopped = budget.stopped.or(hop_limit).or(scope_limit);
    Ok(LookupScan {
        terminal_trees,
        files,
        skipped,
        unrepresentable_paths,
        reexports,
    })
}

struct ResolvedTarget<'a> {
    request: &'a LookupRequest<'a>,
    file: &'a File,
    function: &'a Function,
    name: &'a str,
}

fn resolve_lookup_target<'a>(
    request: &'a LookupRequest<'a>,
    scan: &'a LookupScan,
    budget: &ScanBudget,
) -> Result<ResolvedTarget<'a>, String> {
    let file = scan.files.get(request.target_path).ok_or_else(|| {
        budget
            .stopped
            .unwrap_or("selected source is ineligible, unreadable or invalid JS/TS")
            .to_owned()
    })?;
    let function = request
        .unique_function(file)
        .ok_or("selected function is absent or ambiguous")?;
    if request.mode == LookupMode::References && !function.supported {
        return Err("selected function binding is unresolved".into());
    }
    let name = function
        .decoded_name
        .as_deref()
        .unwrap_or_else(|| function.spelling.source_text(&file.source));
    Ok(ResolvedTarget {
        request,
        file,
        function,
        name,
    })
}

fn lookup_mode_with_budget(
    root: &Path,
    args: &Value,
    mut budget: ScanBudget,
    references: bool,
    session: Option<&mut exclusions::Session>,
) -> Result<Value, String> {
    let request = parse_lookup_request(root, args, references)?;
    let scan = scan_lookup(root, &request, &mut budget, session)?;
    let target = resolve_lookup_target(&request, &scan, &budget)?;
    match request.mode {
        LookupMode::Callers => results::callers(root, &scan, target, &mut budget),
        LookupMode::Callees => results::callees(root, &scan, target, &budget),
        LookupMode::References => results::references(root, &scan, target, &budget),
    }
}

#[cfg(all(test, unix))]
mod tests {
    use super::*;
    use std::{ffi::OsString, os::unix::ffi::OsStringExt};

    #[test]
    fn public_visit_default_preserves_other_scan_policies() {
        let mut budget = ScanBudget::public();
        assert!(budget.visit(4_000_001).is_ok());
        assert!(budget.visit(11_999_999).is_ok());
        assert_eq!(
            budget.visit(1),
            Err("caller analysis exceeds AST visit budget")
        );
        assert_eq!(ScanBudget::new().visits, Some(4_000_000));
    }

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
        assert_eq!(refreshed["coverage"], "partial");
        assert_eq!(
            refreshed["unresolved_import_files"],
            json!(["first.ts", "second.ts"])
        );
        assert_eq!(refreshed["caller_count"], 0);
        Ok(())
    })();
    fixture.close()?;
    result
}
