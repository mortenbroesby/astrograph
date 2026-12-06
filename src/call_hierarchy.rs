//! Bounded, live-source direct callers and callees. Binding identity comes from Oxc.
use crate::{local_import, search, walker};
use oxc_allocator::Allocator;
use oxc_ast::{AstKind, ast::*};
use oxc_span::{GetSpan, SourceType, Span};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, HashSet},
    path::{Path, PathBuf},
    rc::Rc,
};

#[path = "verified_call_path.rs"]
pub(crate) mod verified_call_path;

const LIMITS: &[&str] = &[
    "Unwritten JS/TS named function bindings (excluding shared parameters with mapped arguments); named callers, direct identifier calls and immutable const aliases only (up to 32 alias propagation rounds)",
    "Direct relative named imports of directly exported functions; no re-exports, default/namespace imports or package resolution",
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
}
impl Function {
    fn has_name(&self, source: &str, name: &str) -> bool {
        self.decoded_name.as_deref() == Some(name) || self.spelling.source_text(source) == name
    }
}
struct File {
    source: String,
    functions: Vec<Function>,
    edges: Vec<Edge>,
    references: Vec<Reference>,
    unresolved_imports: usize,
}
struct Reference {
    site: Span,
    target: Rc<Target>,
}
struct Edge {
    caller: Caller,
    call: Span,
    target: Option<Rc<Target>>,
}
struct Caller {
    name: String,
    span: Span,
}
struct Target {
    path: Rc<Path>,
    name: String,
    via_import: bool,
    declaration: Option<Span>,
    import: Option<Span>,
}

struct ScanBudget {
    visits: usize,
    edges: usize,
    label_bytes: usize,
    max_label: usize,
    config_by_directory: BTreeMap<PathBuf, bool>,
    config_directories_left: usize,
    // Owned relative paths, bounded by eligible source paths; reset each query.
    uniqueness_by_path: BTreeMap<PathBuf, bool>,
    directory_entries_left: usize,
    stopped: Option<&'static str>,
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
            .ok_or("caller analysis exceeds importer configuration budget")?;
        let allowed = local_import::config_allows_lookup(root, importer);
        self.config_by_directory
            .insert(directory.to_owned(), allowed);
        Ok(allowed)
    }

    fn visit(&mut self, count: usize) -> Result<(), &'static str> {
        self.visits = self
            .visits
            .checked_sub(count)
            .ok_or("caller analysis exceeds AST visit budget")?;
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
        self.edges = edges;
        self.label_bytes = label_bytes;
        Ok(())
    }
}

fn source_extension(path: &Path) -> bool {
    matches!(
        path.extension().and_then(|ext| ext.to_str()),
        Some("js" | "jsx" | "mjs" | "cjs" | "ts" | "tsx" | "mts" | "cts")
    )
}

fn syntax(path: &Path) -> Option<SourceType> {
    SourceType::from_path(path).ok()
}

// JSON source paths must identify the original bytes without lossy replacement.
fn retain_json_paths(paths: &mut Vec<PathBuf>) -> usize {
    let count = paths.len();
    paths.retain(|path| path.to_str().is_some());
    count - paths.len()
}

fn import_path(
    root: &Path,
    path: &Path,
    specifier: &str,
    paths: &[PathBuf],
) -> Option<(PathBuf, bool)> {
    let base = local_import::target_path(path, specifier)?;
    if source_extension(&base) {
        // TypeScript can substitute a typed source for a written JS suffix.
        let substitutes: &[&str] = match base.extension().and_then(|ext| ext.to_str()) {
            Some("js" | "jsx") => &["ts", "tsx", "d.ts"],
            Some("mjs") => &["mts", "d.mts"],
            Some("cjs") => &["cts", "d.cts"],
            _ => &[],
        };
        if syntax(path)?.is_typescript()
            && substitutes.iter().any(|ext| {
                root.join(base.with_extension(ext))
                    .symlink_metadata()
                    .is_ok()
            })
        {
            return None;
        }
        return paths.contains(&base).then_some((base, false));
    }
    let append_suffix = |ext: &str| {
        let mut name = base.as_os_str().to_owned();
        name.push(".");
        name.push(ext);
        PathBuf::from(name)
    };
    if ["d.ts", "d.mts", "d.cts"]
        .iter()
        .any(|ext| root.join(append_suffix(ext)).symlink_metadata().is_ok())
    {
        return None;
    }
    let candidates: Vec<_> = ["js", "jsx", "mjs", "cjs", "ts", "tsx", "mts", "cts"]
        .iter()
        .map(|ext| append_suffix(ext))
        .filter(|p| root.join(p).symlink_metadata().is_ok())
        .collect();
    let [candidate] = candidates.as_slice() else {
        return None;
    };
    paths.contains(candidate).then(|| (candidate.clone(), true))
}

#[cfg(test)]
fn analyze(
    root: &Path,
    path: &Path,
    paths: &[PathBuf],
    source: String,
    budget: &mut ScanBudget,
) -> Result<Option<File>, &'static str> {
    analyze_mode(root, path, paths, source, budget, false, None)
}

fn analyze_mode(
    root: &Path,
    path: &Path,
    paths: &[PathBuf],
    source: String,
    budget: &mut ScanBudget,
    outgoing: bool,
    reference_selection: Option<(&Path, &str)>,
) -> Result<Option<File>, &'static str> {
    let arena = Allocator::default();
    let Some(syntax) = syntax(path) else {
        return Ok(None);
    };
    let parsed = oxc_parser::Parser::new(&arena, &source, syntax).parse();
    if parsed.panicked || !parsed.errors.is_empty() {
        return Ok(None);
    }
    let analysis = oxc_semantic::SemanticBuilder::new()
        .with_check_syntax_error(true)
        .build(&parsed.program);
    if !analysis.errors.is_empty() {
        return Ok(None);
    }
    let semantic = analysis.semantic;
    let nodes = semantic.nodes();
    let scoping = semantic.scoping();
    // Dynamic scope and direct eval can invalidate lexical binding identity.
    // Decline the entire file rather than publish a potentially wrong edge.
    budget.visit(nodes.len())?;
    if nodes.iter().any(|node| match node.kind() {
        AstKind::WithStatement(_) => true,
        AstKind::CallExpression(call) => {
            matches!(call.callee.get_inner_expression(), Expression::Identifier(id) if id.name == "eval")
        }
        _ => false,
    }) {
        return Ok(None);
    }
    // Declarator initializers, loop heads and mapped arguments can assign
    // bindings without producing Oxc identifier write references. A sloppy
    // function with simple parameters aliases its parameters through arguments;
    // strict mode and non-simple parameter lists do not create that mapping.
    budget.visit(nodes.len())?;
    let mut assigned_vars = HashSet::new();
    for node in nodes.iter() {
        if let AstKind::Function(function) = node.kind()
            && function
                .scope_id
                .get()
                .is_some_and(|scope| !scoping.scope_flags(scope).is_strict_mode())
            && function.params.rest.is_none()
            && function.params.items.iter().all(|parameter| {
                parameter.initializer.is_none() && parameter.pattern.is_binding_identifier()
            })
        {
            assigned_vars.extend(function.params.items.iter().filter_map(|parameter| {
                parameter.pattern.get_binding_identifier()?.symbol_id.get()
            }));
        }
        let AstKind::VariableDeclaration(var) = node.kind() else {
            continue;
        };
        if var.kind != VariableDeclarationKind::Var {
            continue;
        }
        let iteration_assignment = match nodes.parent_kind(node.id()) {
            AstKind::ForInStatement(iteration) => iteration.left.span() == var.span,
            AstKind::ForOfStatement(iteration) => iteration.left.span() == var.span,
            _ => false,
        };
        for declaration in &var.declarations {
            if !iteration_assignment && declaration.init.is_none() {
                continue;
            }
            assigned_vars.extend(
                declaration
                    .id
                    .get_binding_identifiers()
                    .iter()
                    .filter_map(|id| id.symbol_id.get()),
            );
        }
    }
    let references = reference_selection.is_some();
    let file_path: Rc<Path> = Rc::from(path);
    let mut bindings = std::collections::HashMap::new();
    let mut functions = Vec::new();
    let mut unresolved_imports = 0;
    budget.visit(nodes.len())?;
    for node in nodes.iter() {
        match node.kind() {
            AstKind::Function(function) if function.body.is_some() => {
                if let Some(id) = &function.id {
                    if let Some(symbol) = id.symbol_id.get() {
                        budget.visit(scoping.get_resolved_reference_ids(symbol).len())?;
                    }
                    let immutable = id.symbol_id.get().is_some_and(|symbol| {
                        !assigned_vars.contains(&symbol)
                            && !scoping
                                .get_resolved_references(symbol)
                                .any(|r| r.is_write())
                    });
                    // Reassignment changes a callable value, but the
                    // identifier still denotes the same lexical binding.
                    let supported = id.symbol_id.get().is_some() && (references || immutable);
                    let record = Function {
                        supported,
                        spelling: id.span,
                        decoded_name: (id.name.len() <= 1024
                            && id.name.as_str() != id.span.source_text(&source))
                        .then(|| id.name.to_string()),
                        span: function.span,
                        exported: matches!(
                            nodes.parent_kind(node.id()),
                            AstKind::ExportNamedDeclaration(_)
                        ) && matches!(
                            nodes.ancestors(node.id()).nth(1).map(|n| n.kind()),
                            Some(AstKind::Program(_))
                        ) && supported,
                    };
                    if let Some(symbol) = id.symbol_id.get()
                        && supported
                        // Longer targets cannot fit the public selection ID.
                        && id.name.len() <= 1024
                    {
                        bindings.insert(
                            symbol,
                            Rc::new(Target {
                                path: Rc::clone(&file_path),
                                name: id.name.to_string(),
                                via_import: false,
                                declaration: Some(function.span),
                                import: None,
                            }),
                        );
                    }
                    functions.push(record);
                }
            }
            AstKind::ImportDeclaration(import) if !import.import_kind.is_type() => {
                let specifier = import.source.value.as_str();
                if !(specifier.starts_with("./") || specifier.starts_with("../")) {
                    continue;
                }
                if !import.specifiers.iter().flatten().any(|binding|
                    matches!(binding, ImportDeclarationSpecifier::ImportSpecifier(named) if !named.import_kind.is_type()))
                    || !budget.config_allows(root, path)? {
                    unresolved_imports += 1;
                    continue;
                }
                // Resolution scans the eligible paths; charge it to the same query.
                budget.visit(paths.len())?;
                if let Some((destination, needs_unique_filename)) =
                    import_path(root, path, specifier, paths)
                {
                    if needs_unique_filename && !budget.unique_import(root, &destination)? {
                        unresolved_imports += 1;
                        continue;
                    }
                    let destination: Rc<Path> = Rc::from(destination);
                    for specifier in import.specifiers.iter().flatten() {
                        if let ImportDeclarationSpecifier::ImportSpecifier(binding) = specifier
                            && !binding.import_kind.is_type()
                            && let ModuleExportName::IdentifierName(original) = &binding.imported
                            && original.name.len() <= 1024
                            && let Some(symbol) = binding.local.symbol_id.get()
                        {
                            budget.visit(scoping.get_resolved_reference_ids(symbol).len())?;
                            if scoping
                                .get_resolved_references(symbol)
                                .any(|r| r.is_write())
                            {
                                continue;
                            }
                            bindings.insert(
                                symbol,
                                Rc::new(Target {
                                    path: Rc::clone(&destination),
                                    name: original.name.to_string(),
                                    via_import: true,
                                    declaration: None,
                                    import: Some(import.span),
                                }),
                            );
                        }
                    }
                } else {
                    unresolved_imports += 1;
                }
            }
            _ => {}
        }
    }
    // Enumerate the original binding before aliases are propagated for calls.
    // Oxc resolves lexical shadowing; declaration names and property names are
    // not IdentifierReference nodes. Retain only bounded spans and shared targets.
    let mut uses = Vec::new();
    if let Some((selected_path, selection_name)) = reference_selection {
        // The target file is scanned first. Resolve an escaped spelling
        // locally before charging the reference budget for retained sites.
        let selected_name = if path == selected_path {
            functions
                .iter()
                .find(|function| function.has_name(&source, selection_name))
                .and_then(|function| function.decoded_name.as_deref())
                .unwrap_or(selection_name)
        } else {
            selection_name
        };
        budget.visit(nodes.len())?;
        for node in nodes.iter() {
            let AstKind::IdentifierReference(reference) = node.kind() else {
                continue;
            };
            let Some(target) = reference
                .reference_id
                .get()
                .and_then(|r| scoping.get_reference(r).symbol_id())
                .and_then(|symbol| bindings.get(&symbol))
            else {
                continue;
            };
            if target.path.as_ref() != selected_path || target.name != selected_name {
                continue;
            }
            if let Err(reason) = budget.retain_edge("") {
                budget.stopped = Some(reason);
                break;
            }
            uses.push(Reference {
                site: reference.span,
                target: Rc::clone(target),
            });
        }
        uses.sort_by_key(|reference| reference.site.start);
        return Ok(Some(File {
            source,
            functions,
            edges: Vec::new(),
            references: uses,
            unresolved_imports,
        }));
    }
    // Propagate simple immutable aliases to a fixed point, independent of AST order.
    for _ in 0..32 {
        let before = bindings.len();
        if let Err(reason) = budget.visit(nodes.len()) {
            budget.stopped = Some(reason);
            break;
        }
        for node in nodes.iter() {
            let AstKind::VariableDeclarator(decl) = node.kind() else {
                continue;
            };
            if decl.kind != VariableDeclarationKind::Const {
                continue;
            }
            let BindingPattern::BindingIdentifier(local) = &decl.id else {
                continue;
            };
            let Some(Expression::Identifier(reference)) = &decl.init else {
                continue;
            };
            let Some(symbol) = local.symbol_id.get() else {
                continue;
            };
            if let Err(reason) = budget.visit(scoping.get_resolved_reference_ids(symbol).len()) {
                budget.stopped = Some(reason);
                break;
            }
            if scoping
                .get_resolved_references(symbol)
                .any(|r| r.is_write())
            {
                continue;
            }
            let Some(target) = reference
                .reference_id
                .get()
                .and_then(|r| scoping.get_reference(r).symbol_id())
                .and_then(|s| bindings.get(&s))
                .cloned()
            else {
                continue;
            };
            bindings.insert(symbol, target);
        }
        if bindings.len() == before {
            break;
        }
    }
    let mut edges = Vec::new();
    if budget.stopped.is_none() {
        budget.stopped = budget.visit(nodes.len()).err();
    }
    'calls: for node in nodes.iter() {
        if budget.stopped.is_some() {
            break;
        }
        let AstKind::CallExpression(call) = node.kind() else {
            continue;
        };
        let target = match &call.callee {
            Expression::Identifier(reference) => reference
                .reference_id
                .get()
                .and_then(|r| scoping.get_reference(r).symbol_id())
                .and_then(|s| bindings.get(&s)),
            _ => None,
        };
        if target.is_none() && !outgoing {
            continue;
        }
        let mut caller = None;
        for id in nodes.ancestor_ids(node.id()) {
            if let Err(reason) = budget.visit(1) {
                budget.stopped = Some(reason);
                break 'calls;
            }
            match nodes.kind(id) {
                // Only instance values are deferred; static values and computed keys run immediately.
                AstKind::PropertyDefinition(field)
                    if !field.r#static
                        && field
                            .value
                            .as_ref()
                            .is_some_and(|value| value.span().contains_inclusive(call.span)) =>
                {
                    break;
                }
                AstKind::AccessorProperty(field)
                    if !field.r#static
                        && field
                            .value
                            .as_ref()
                            .is_some_and(|value| value.span().contains_inclusive(call.span)) =>
                {
                    break;
                }
                AstKind::Function(function) => {
                    let name = if let Some(id) = &function.id {
                        Some(id.name.as_str())
                    } else {
                        match nodes.parent_kind(id) {
                            AstKind::AssignmentExpression(assignment) => {
                                Some(assignment.left.span().source_text(&source))
                            }
                            AstKind::VariableDeclarator(decl) => {
                                Some(decl.id.span().source_text(&source))
                            }
                            _ => None,
                        }
                    };
                    caller = name.map(|name| (name, function.span));
                    break;
                }
                AstKind::ArrowFunctionExpression(arrow) => {
                    if let AstKind::VariableDeclarator(decl) = nodes.parent_kind(id) {
                        caller = Some((decl.id.span().source_text(&source), arrow.span));
                    }
                    break;
                }
                _ => {}
            }
        }
        if let Some((name, span)) = caller {
            if let Err(reason) = budget.retain_edge(name) {
                budget.stopped = Some(reason);
                break;
            }
            edges.push(Edge {
                caller: Caller {
                    name: name.to_owned(),
                    span,
                },
                call: call.span,
                target: target.map(Rc::clone),
            });
        }
    }
    Ok(Some(File {
        source,
        functions,
        edges,
        references: uses,
        unresolved_imports,
    }))
}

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
    lookup_mode(root, args, false)
}

pub(crate) fn reference_lookup(root: &Path, args: &Value) -> Result<Value, String> {
    lookup_mode(root, args, true)
}

fn lookup_mode(root: &Path, args: &Value, references: bool) -> Result<Value, String> {
    let budget = ScanBudget::new();
    lookup_mode_with_budget(root, args, budget, references)
}

impl ScanBudget {
    fn new() -> Self {
        Self {
            visits: 4_000_000,
            edges: 16_384,
            label_bytes: 1024 * 1024,
            max_label: 1024,
            config_by_directory: BTreeMap::new(),
            config_directories_left: 16,
            uniqueness_by_path: BTreeMap::new(),
            directory_entries_left: 32_768,
            stopped: None,
        }
    }
}

#[cfg(test)]
fn lookup_with_budget(root: &Path, args: &Value, budget: ScanBudget) -> Result<Value, String> {
    lookup_mode_with_budget(root, args, budget, false)
}

fn exact_selection(suffix: &str) -> Option<(Span, &str)> {
    let (start, tail) = suffix.strip_prefix('@')?.split_once(':')?;
    let (end, source_id) = tail.split_once(':')?;
    let start = start.parse::<u32>().ok()?;
    let end = end.parse::<u32>().ok()?;
    (start < end && source_id.len() == 64 && source_id.bytes().all(|byte| byte.is_ascii_hexdigit()))
        .then(|| (Span::new(start, end), source_id))
}

fn lookup_mode_with_budget(
    root: &Path,
    args: &Value,
    mut budget: ScanBudget,
    references: bool,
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
    let mut reference_name: Option<String> = None;
    for path in scan_order {
        if outgoing && path != target_path && !outgoing_paths.contains(path.as_path()) {
            continue;
        }
        let Some(source) = search::read_source(root, path) else {
            skipped.push(path.clone());
            continue;
        };
        if path == target_path
            && let Some((_, identity)) = selection
            && identity != local_import::source_identity(root, target_path, &source)
        {
            return fail("stale declaration selection; reopen current source evidence");
        }
        total += source.len();
        if total > 16 * 1024 * 1024 {
            return fail("caller scope exceeds 16 MiB of source");
        }
        match analyze_mode(
            root,
            path,
            &paths,
            source,
            &mut budget,
            outgoing && path == target_path,
            references.then_some((target_path, reference_name.as_deref().unwrap_or(name))),
        ) {
            Ok(Some(file)) => {
                if references && path == target_path {
                    reference_name = file
                        .functions
                        .iter()
                        .find(|function| function.has_name(&file.source, name))
                        .and_then(|function| function.decoded_name.clone());
                }
                if outgoing && path == target_path {
                    let mut matches = file.functions.iter().filter(|function| {
                        function.has_name(&file.source, name)
                            && selection.is_none_or(|(span, _)| function.span == span)
                    });
                    if let (Some(selected), None) = (matches.next(), matches.next()) {
                        outgoing_paths.extend(
                            file.edges
                                .iter()
                                .filter(|edge| edge.caller.span == selected.span)
                                .filter_map(|edge| {
                                    edge.target.as_ref().map(|target| Rc::clone(&target.path))
                                }),
                        );
                    }
                }
                files.insert(path.clone(), file);
            }
            Ok(None) => skipped.push(path.clone()),
            Err(reason) => budget.stopped = Some(reason),
        }
        if budget.stopped.is_some() {
            break;
        }
    }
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
                bytes += crate::response::outline_row_bytes(&row, true) + 1;
                if rows.len() >= 1000 || bytes > 512 * 1024 {
                    truncated = true;
                    break 'files;
                }
                rows.push(row);
            }
        }
        for (path, file) in &files {
            if search::read_source(root, path).as_deref() != Some(&file.source) {
                return fail("source changed during reference lookup; retry");
            }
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
                if let Some(file) = files.get(destination.path.as_ref()) {
                    let matches: Vec<_> = file
                        .functions
                        .iter()
                        .filter(|function| {
                            if let Some(span) = destination.declaration {
                                function.span == span
                            } else {
                                function.exported
                                    && function.has_name(&file.source, &destination.name)
                            }
                        })
                        .collect();
                    if let [function] = matches.as_slice() {
                        row["status"] = json!("resolved");
                        row.as_object_mut()
                            .expect("row is an object")
                            .remove("reason");
                        row["destination"] =
                            local_import::endpoint(&destination.path, &file.source, function.span);
                    }
                }
            }
            callees.push(row);
        }
        for (path, file) in &files {
            if search::read_source(root, path).as_deref() != Some(&file.source) {
                return fail("source changed during callee lookup; retry");
            }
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
        if value.to_string().len() > 1024 * 1024 {
            return fail("callee JSON result exceeds 1 MiB");
        }
        return Ok(value);
    }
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
            let site = local_import::endpoint(path, &file.source, edge.call);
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
    for (path, file) in &files {
        if search::read_source(root, path).as_deref() != Some(&file.source) {
            return fail("source changed during caller lookup; retry");
        }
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
    if value.to_string().len() > 1024 * 1024 {
        return fail("caller JSON result exceeds 1 MiB");
    }
    Ok(value)
}

#[cfg(all(test, unix))]
mod tests {
    use super::*;
    use std::{ffi::OsString, os::unix::ffi::OsStringExt};

    #[test]
    fn copy_only_selectable_escaped_declaration_names() -> Result<(), &'static str> {
        let mut budget = ScanBudget {
            visits: 1000,
            edges: 1,
            label_bytes: 1024,
            max_label: 1024,
            config_by_directory: BTreeMap::new(),
            config_directories_left: 16,
            uniqueness_by_path: BTreeMap::new(),
            directory_entries_left: 32_768,
            stopped: None,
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
            visits: 1000,
            edges: 2,
            label_bytes: 6,
            max_label: 3,
            config_by_directory: BTreeMap::new(),
            config_directories_left: 16,
            uniqueness_by_path: BTreeMap::new(),
            directory_entries_left: 32_768,
            stopped: None,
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
    fn small_scan_budgets_are_shared_across_files() -> Result<(), Box<dyn std::error::Error>> {
        let root =
            std::env::temp_dir().join(format!("astrograph-caller-budget-{}", std::process::id()));
        std::fs::create_dir(&root)?;
        let root = root.canonicalize()?;
        let source = "export function hit() {}\nfunction one() { hit(); }\n";
        std::fs::write(root.join("z.ts"), source)?;
        std::fs::write(
            root.join("a.ts"),
            "import { hit } from './z.ts';\nfunction two() { hit(); }\n",
        )?;
        let args = json!({"repo": root, "symbol_id":"z.ts::hit#function"});
        let budget = || ScanBudget {
            visits: 1000,
            edges: 10,
            label_bytes: 20,
            max_label: 3,
            config_by_directory: BTreeMap::new(),
            config_directories_left: 16,
            uniqueness_by_path: BTreeMap::new(),
            directory_entries_left: 32_768,
            stopped: None,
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
                    visits: 1000 - measured.visits,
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
        std::fs::remove_dir_all(root)?;
        Ok(())
    }

    #[test]
    fn config_budget_charges_each_importer_directory_once() -> Result<(), Box<dyn std::error::Error>>
    {
        let root =
            std::env::temp_dir().join(format!("astrograph-caller-config-{}", std::process::id()));
        std::fs::create_dir(&root)?;
        let root = root.canonicalize()?;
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
                visits: 1000,
                edges: 10,
                label_bytes: 32,
                max_label: 16,
                config_by_directory: BTreeMap::new(),
                config_directories_left: 1,
                uniqueness_by_path: BTreeMap::new(),
                directory_entries_left: 32_768,
                stopped: None,
            },
        )?;
        assert_eq!(partial["coverage"], "partial");
        assert_eq!(
            partial["coverage_reason"],
            "caller analysis exceeds importer configuration budget"
        );
        assert_eq!(partial["caller_count"], 2);
        assert_eq!(lookup(&root, &args)?["caller_count"], 3);
        std::fs::remove_dir_all(root)?;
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
    let root = std::env::temp_dir().join(format!(
        "astrograph-caller-uniqueness-{}",
        std::process::id()
    ));
    std::fs::create_dir(&root)?;
    let root = root.canonicalize()?;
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
            visits: 1000,
            edges: 10,
            label_bytes: 64,
            max_label: 16,
            config_by_directory: BTreeMap::new(),
            config_directories_left: 16,
            uniqueness_by_path: BTreeMap::new(),
            directory_entries_left,
            stopped: None,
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
    std::fs::remove_dir_all(&root)?;
    result
}
