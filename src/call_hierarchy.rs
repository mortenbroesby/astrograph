//! Bounded, live-source direct callers. Binding identity comes from Oxc, not names.
use crate::{local_import, search, walker};
use oxc_allocator::Allocator;
use oxc_ast::{AstKind, ast::*};
use oxc_span::{GetSpan, SourceType, Span};
use serde_json::{Value, json};
use std::{
    collections::BTreeMap,
    path::{Path, PathBuf},
};

const LIMITS: &[&str] = &[
    "Unwritten JS/TS named function bindings; named callers, direct identifier calls and immutable const aliases only (up to 32 alias propagation rounds)",
    "Direct relative named imports of directly exported functions; no re-exports, default/namespace imports or package resolution",
    "Deferred instance-field values have no supported named caller; namespace members are not module exports; explicit JS imports from TypeScript with competing typed sources and extensionless imports with competing declaration files are unresolved",
    "No member, dynamic, callback or CommonJS dispatch; eval/with-containing files are skipped; no runtime execution proof",
    "Depth one only; ignore rules, 512 KiB per file, 2000 eligible files and 16 MiB total source",
    "At most 1000 call sites, 256 KiB combined call expression bytes and 1 MiB JSON result; oversized results error",
    "Files are read live and rechecked before publication; concurrent edits can require a retry",
];

struct Function {
    name: String,
    span: Span,
    exported: bool,
}
struct File {
    source: String,
    functions: Vec<Function>,
    edges: Vec<Edge>,
}
struct Edge {
    caller: Function,
    call: Span,
    target_path: PathBuf,
    target_name: String,
    via_import: bool,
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

fn import_path(root: &Path, path: &Path, specifier: &str, paths: &[PathBuf]) -> Option<PathBuf> {
    if !local_import::config_allows_lookup(root, path) {
        return None;
    }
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
        return paths.contains(&base).then_some(base);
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
    (paths.contains(candidate) && local_import::has_unique_filename(&root.join(candidate)))
        .then(|| candidate.clone())
}

fn analyze(root: &Path, path: &Path, paths: &[PathBuf], source: String) -> Option<File> {
    let arena = Allocator::default();
    let parsed = oxc_parser::Parser::new(&arena, &source, syntax(path)?).parse();
    if parsed.panicked || !parsed.errors.is_empty() {
        return None;
    }
    let analysis = oxc_semantic::SemanticBuilder::new()
        .with_check_syntax_error(true)
        .build(&parsed.program);
    if !analysis.errors.is_empty() {
        return None;
    }
    let semantic = analysis.semantic;
    let nodes = semantic.nodes();
    let scoping = semantic.scoping();
    // Dynamic scope and direct eval can invalidate lexical binding identity.
    // Decline the entire file rather than publish a potentially wrong edge.
    if nodes.iter().any(|node| match node.kind() {
        AstKind::WithStatement(_) => true,
        AstKind::CallExpression(call) => {
            matches!(&call.callee, Expression::Identifier(id) if id.name == "eval")
        }
        _ => false,
    }) {
        return None;
    }
    let mut bindings = std::collections::HashMap::new();
    let mut functions = Vec::new();
    for node in nodes.iter() {
        match node.kind() {
            AstKind::Function(function) if function.body.is_some() => {
                if let Some(id) = &function.id {
                    let immutable = id.symbol_id.get().is_some_and(|symbol| {
                        !scoping
                            .get_resolved_references(symbol)
                            .any(|r| r.is_write())
                    });
                    let record = Function {
                        name: id.name.to_string(),
                        span: function.span,
                        exported: matches!(
                            nodes.parent_kind(node.id()),
                            AstKind::ExportNamedDeclaration(_)
                        ) && matches!(
                            nodes.ancestors(node.id()).nth(1).map(|n| n.kind()),
                            Some(AstKind::Program(_))
                        ) && immutable,
                    };
                    if let Some(symbol) = id.symbol_id.get()
                        && !scoping
                            .get_resolved_references(symbol)
                            .any(|r| r.is_write())
                    {
                        bindings.insert(symbol, (path.to_path_buf(), record.name.clone(), false));
                    }
                    functions.push(record);
                }
            }
            AstKind::ImportDeclaration(import) if !import.import_kind.is_type() => {
                if let Some(destination) =
                    import_path(root, path, import.source.value.as_str(), paths)
                {
                    for specifier in import.specifiers.iter().flatten() {
                        if let ImportDeclarationSpecifier::ImportSpecifier(binding) = specifier
                            && !binding.import_kind.is_type()
                            && let ModuleExportName::IdentifierName(original) = &binding.imported
                            && let Some(symbol) = binding.local.symbol_id.get()
                            && !scoping
                                .get_resolved_references(symbol)
                                .any(|r| r.is_write())
                        {
                            bindings.insert(
                                symbol,
                                (destination.clone(), original.name.to_string(), true),
                            );
                        }
                    }
                }
            }
            _ => {}
        }
    }
    // Propagate simple immutable aliases to a fixed point, independent of AST order.
    for _ in 0..32 {
        let before = bindings.len();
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
    for node in nodes.iter() {
        let AstKind::CallExpression(call) = node.kind() else {
            continue;
        };
        let Expression::Identifier(reference) = &call.callee else {
            continue;
        };
        let Some((target_path, target_name, via_import)) = reference
            .reference_id
            .get()
            .and_then(|r| scoping.get_reference(r).symbol_id())
            .and_then(|s| bindings.get(&s))
        else {
            continue;
        };
        let mut caller = None;
        for id in nodes.ancestor_ids(node.id()) {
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
                        Some(id.name.to_string())
                    } else {
                        match nodes.parent_kind(id) {
                            AstKind::AssignmentExpression(assignment) => {
                                Some(assignment.left.span().source_text(&source).to_string())
                            }
                            AstKind::VariableDeclarator(decl) => {
                                Some(decl.id.span().source_text(&source).to_string())
                            }
                            _ => None,
                        }
                    };
                    caller = name.map(|name| Function {
                        name,
                        span: function.span,
                        exported: false,
                    });
                    break;
                }
                AstKind::ArrowFunctionExpression(arrow) => {
                    if let AstKind::VariableDeclarator(decl) = nodes.parent_kind(id) {
                        caller = Some(Function {
                            name: decl.id.span().source_text(&source).to_string(),
                            span: arrow.span,
                            exported: false,
                        });
                    }
                    break;
                }
                _ => {}
            }
        }
        if let Some(caller) = caller {
            edges.push(Edge {
                caller,
                call: call.span,
                target_path: target_path.clone(),
                target_name: target_name.clone(),
                via_import: *via_import,
            });
        }
    }
    Some(File {
        source,
        functions,
        edges,
    })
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
    if args.get("direction").is_some_and(|v| v != "callers")
        || args.get("depth").is_some_and(|v| v.as_u64() != Some(1))
        || args.get("format").is_some_and(|v| v != "json")
    {
        return fail("supported scope: direction=callers, depth=1, format=json");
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
    let Some((relative, name)) = symbol_id
        .strip_suffix("#function")
        .and_then(|s| s.split_once("::"))
    else {
        return fail("supported symbol_id: relative/path::name#function");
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
    let mut total = 0;
    for path in &paths {
        let Some(source) = search::read_source(root, path) else {
            skipped.push(path.clone());
            continue;
        };
        total += source.len();
        if total > 16 * 1024 * 1024 {
            return fail("caller scope exceeds 16 MiB of source");
        }
        if let Some(file) = analyze(root, path, &paths, source) {
            files.insert(path.clone(), file);
        } else {
            skipped.push(path.clone());
        }
    }
    let Some(target_file) = files.get(target_path) else {
        return fail("selected source is ineligible, unreadable or invalid JS/TS");
    };
    let selected: Vec<_> = target_file
        .functions
        .iter()
        .filter(|f| f.name == name)
        .collect();
    let [target] = selected.as_slice() else {
        return fail("selected function is absent or ambiguous");
    };
    let mut callers = BTreeMap::<(PathBuf, u32), Value>::new();
    let mut site_count = 0;
    let mut site_bytes = 0;
    for (path, file) in &files {
        for edge in &file.edges {
            if edge.target_path != target_path
                || edge.target_name != name
                || (edge.via_import && !target.exported)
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
                    "name":edge.caller.name,"file":path,"line":local_import::endpoint(path, &file.source, edge.caller.span)["start_line"],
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
    fn count_unrepresentable_source_paths_before_analysis() {
        let invalid = PathBuf::from(OsString::from_vec(b"bad-\xff.ts".to_vec()));
        assert!(source_extension(&invalid));
        let valid = PathBuf::from("valid.ts");
        let mut paths = vec![invalid, valid.clone()];
        assert_eq!(retain_json_paths(&mut paths), 1);
        assert_eq!(paths, [valid]);
    }
}
