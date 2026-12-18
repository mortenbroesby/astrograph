//! Verify one direct named TypeScript import against current checkout bytes.
use crate::{search, source_range::ByteSpan, walker};
use serde_json::{Value, json};
use std::{
    borrow::Cow,
    io,
    path::{Path, PathBuf},
};
mod destination;
mod workspace_package;
pub(crate) use workspace_package::{
    PackageTarget, historical_package_target, package_target, supported_package_subpath,
};
mod returned_object;
pub(crate) mod use_site;

use tree_sitter::{Node, Tree};

#[cfg(test)]
thread_local! {
    static TEST_PARSE_COUNTS: std::cell::RefCell<std::collections::BTreeMap<PathBuf, usize>> =
        const { std::cell::RefCell::new(std::collections::BTreeMap::new()) };
}

#[cfg(test)]
pub(crate) fn reset_test_parse_counts() {
    TEST_PARSE_COUNTS.with(|counts| counts.borrow_mut().clear());
}

#[cfg(test)]
pub(crate) fn test_parse_count(path: &Path) -> usize {
    TEST_PARSE_COUNTS.with(|counts| counts.borrow().get(path).copied().unwrap_or_default())
}

// Invocation sites arrive in source order. Keep the furthest start and its
// one-based line. Nested boundaries and earlier imports never move it back.
pub(crate) struct EndpointLookup<'a> {
    path: &'a Path,
    source: &'a str,
    offset: usize,
    line: usize,
}

impl<'a> EndpointLookup<'a> {
    pub(crate) fn new(path: &'a Path, source: &'a str) -> Self {
        Self {
            path,
            source,
            offset: 0,
            line: 1,
        }
    }

    fn coordinates(&mut self, span: ByteSpan) -> Value {
        let start = span.start as usize;
        let newlines =
            |from, to| memchr::memchr_iter(b'\n', &self.source.as_bytes()[from..to]).count();
        let first = if start >= self.offset {
            self.line += newlines(self.offset, start);
            self.offset = start;
            self.line
        } else if start < self.offset - start {
            1 + newlines(0, start)
        } else {
            self.line - newlines(start, self.offset)
        };
        let last = first + newlines(start, span.end as usize);
        json!({"path":self.path,"start_line":first,"end_line":last,
            "start_byte":span.start,"end_byte":span.end})
    }

    pub(crate) fn endpoint(&mut self, span: ByteSpan) -> Value {
        let mut result = self.coordinates(span);
        result["excerpt"] = json!(span.source_text(self.source));
        result
    }
}

pub(crate) fn endpoint(path: &Path, source: &str, span: ByteSpan) -> Value {
    EndpointLookup::new(path, source).endpoint(span)
}

pub(crate) fn endpoint_range(
    path: &Path,
    source: &str,
    range: std::ops::Range<usize>,
) -> Option<Value> {
    Some(endpoint(
        path,
        source,
        ByteSpan::new(range.start.try_into().ok()?, range.end.try_into().ok()?),
    ))
}

// The identity covers the full file snapshot and its active checkout, so even
// same-length edits outside the declaration invalidate earlier evidence.
pub(crate) fn source_identity(root: &Path, path: &Path, source: &str) -> String {
    let mut hash = blake3::Hasher::new();
    hash.update(b"astrograph-declaration-selection-v1");
    for bytes in [
        root.as_os_str().as_encoded_bytes(),
        path.as_os_str().as_encoded_bytes(),
        source.as_bytes(),
    ] {
        hash.update(&(bytes.len() as u64).to_le_bytes());
        hash.update(bytes);
    }
    hash.finalize().to_hex().to_string()
}

pub(crate) fn target_path(importer: &Path, specifier: &str) -> Option<PathBuf> {
    if !specifier.starts_with("./") && !specifier.starts_with("../") {
        return None;
    }
    let mut path = importer.parent()?.to_path_buf();
    let mut saw_name = false;
    for component in specifier.strip_prefix("./").unwrap_or(specifier).split('/') {
        match component {
            ".." if !saw_name && path.pop() => {}
            name if !name.is_empty() && !name.starts_with('.') => {
                path.push(name);
                saw_name = true;
            }
            _ => return None,
        }
    }
    if !saw_name {
        return None;
    }
    Some(path)
}

// A dot can be part of the stem (hook.service). An explicit JS/TS
// suffix must never be extended again, e.g. hook.js -> hook.js.ts.
fn inferred_module(base: &Path) -> bool {
    base.extension().is_none() || crate::declarations::Dialect::from_path(base).is_none()
}

fn append_suffix(base: &Path, suffix: &str) -> PathBuf {
    let mut name = base.as_os_str().to_owned();
    name.push(suffix);
    PathBuf::from(name)
}

pub(crate) fn inferred_candidates(base: &Path) -> Option<[PathBuf; 2]> {
    inferred_module(base).then(|| [".ts", ".tsx"].map(|suffix| append_suffix(base, suffix)))
}

// Resolve only direct local file candidates. An existing ignored or symlinked
// candidate still makes the destination ambiguous.
pub(crate) fn resolve_module_file(
    root: &Path,
    importer: &Path,
    base: PathBuf,
    eligible: impl Fn(&Path) -> bool,
) -> Option<PathBuf> {
    if !config_allows_lookup(root, importer) {
        return None;
    }
    let Some(paths) = inferred_candidates(&base) else {
        return unique_candidate(root, [base], eligible);
    };
    let target = unique_candidate(root, paths, eligible)?;
    // Only expand a dotted stem when the literal file and alternative
    // runtime or declaration targets are demonstrably absent.
    if base.extension().is_some() {
        for suffix in [
            "", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts", ".d.ts", ".d.mts", ".d.cts",
        ] {
            match root.join(append_suffix(&base, suffix)).symlink_metadata() {
                Err(error) if error.kind() == io::ErrorKind::NotFound => {}
                _ => return None,
            }
        }
    }
    Some(target)
}

// Count filesystem entries before filtering. Even an ignored or symlinked
// sibling prevents proof of a unique destination.
pub(crate) fn unique_candidate(
    root: &Path,
    candidates: impl IntoIterator<Item = PathBuf>,
    eligible: impl FnOnce(&Path) -> bool,
) -> Option<PathBuf> {
    let mut destination = None;
    for candidate in candidates {
        match root.join(&candidate).symlink_metadata() {
            Err(error) if error.kind() == io::ErrorKind::NotFound => continue,
            Ok(metadata) if metadata.is_file() && destination.is_none() => {
                destination = Some(candidate);
            }
            _ => return None,
        }
    }
    destination.filter(|path| eligible(path))
}

// TypeScript may resolve a written JS suffix to a typed sibling. The caller
// checks absence against its own live or committed view, including read errors.
pub(crate) fn explicit_target_allowed(
    importer: &Path,
    target: &Path,
    mut absent: impl FnMut(&Path) -> bool,
) -> bool {
    let Some(syntax) = crate::declarations::Dialect::from_path(importer) else {
        return false;
    };
    if !syntax.is_typescript() {
        return true;
    }
    let substitutes: &[&str] = match target.extension().and_then(|ext| ext.to_str()) {
        Some("js" | "jsx") => &["ts", "tsx", "d.ts"],
        Some("mjs") => &["mts", "d.mts"],
        Some("cjs") => &["cts", "d.cts"],
        _ => &[],
    };
    substitutes
        .iter()
        .all(|ext| absent(&target.with_extension(ext)))
}

pub(crate) struct NamedReexport {
    pub path: PathBuf,
    pub name: String,
    pub span: ByteSpan,
}

/// Resolve exactly one explicit relative re-export from the supplied module
/// snapshot. The caller verifies the final declaration and both snapshots.
pub(crate) fn named_reexport(
    root: &Path,
    module: &Path,
    source: &str,
    tree: &Tree,
    name: &str,
    eligible: impl Fn(&Path) -> bool,
    unique: impl FnOnce(&Path) -> bool,
) -> Result<Option<NamedReexport>, ()> {
    let Some(link) = destination::reexport(tree.root_node(), source, name)? else {
        return Ok(None);
    };
    let base = target_path(module, &link.specifier).ok_or(())?;
    let inferred = inferred_module(&base);
    let path = resolve_module_file(root, module, base, eligible).ok_or(())?;
    if path == module
        || crate::declarations::source_type(&path)
            .is_none_or(|syntax| syntax.is_typescript_definition())
        || (inferred && !unique(&path))
    {
        return Err(());
    }
    Ok(Some(NamedReexport {
        path,
        name: link.original,
        span: link.span,
    }))
}

pub(crate) fn is_direct_reexport_destination(tree: &Tree, source: &str, name: &str) -> bool {
    matches!(
        destination::reexport(tree.root_node(), source, name),
        Ok(None)
    )
}

// TypeScript and runtime loaders can prefer different suffixes. When the
// caller asks about an actual use, decline an extensionless link if there is
// another same-stem file or directory, even one ignored by source discovery.
pub(crate) fn has_unique_filename(path: &Path) -> bool {
    check_unique_filename(path, || Ok(())).unwrap_or(false)
}

pub(crate) fn check_unique_filename(
    path: &Path,
    mut visit_entry: impl FnMut() -> Result<(), &'static str>,
) -> Result<bool, &'static str> {
    let (Some(parent), Some(stem)) = (path.parent(), path.file_stem()) else {
        return Ok(false);
    };
    let Ok(entries) = std::fs::read_dir(parent) else {
        return Ok(false);
    };
    for entry in entries {
        visit_entry()?;
        let Ok(entry) = entry else { return Ok(false) };
        let other = entry.path();
        if other != path
            && (other
                .file_name()
                .is_some_and(|n| n.eq_ignore_ascii_case(stem))
                || other
                    .file_stem()
                    .is_some_and(|n| n.eq_ignore_ascii_case(stem)))
        {
            return Ok(false);
        }
    }
    Ok(true)
}

// Only plain, local JSON configurations with settings compatible with this
// direct-file lookup can establish a binding. Never follow a config outside
// the checkout or through a symlink; read_source also bounds each read.
pub(crate) fn config_allows_lookup(root: &Path, importer: &Path) -> bool {
    config_allows_source(importer, |path| match root.join(path).symlink_metadata() {
        Ok(_) => search::read_source(root, path).map(Some).ok_or(()),
        Err(error) if error.kind() == io::ErrorKind::NotFound => Ok(None),
        Err(_) => Err(()),
    })
}

pub(crate) fn config_allows_source(
    importer: &Path,
    read: impl FnMut(&Path) -> Result<Option<String>, ()>,
) -> bool {
    config_allows_resolution(importer, None, read)
}

pub(crate) fn config_allows_resolution(
    importer: &Path,
    workspace_specifier: Option<&str>,
    mut read: impl FnMut(&Path) -> Result<Option<String>, ()>,
) -> bool {
    let workspace_needs_compiler_mode = workspace_specifier.is_some()
        && crate::declarations::Dialect::from_path(importer)
            .is_some_and(|dialect| dialect.is_typescript());
    let mut directory = importer.parent();
    let mut config = None;
    while let Some(dir) = directory {
        let path = dir.join("tsconfig.json");
        match read(&path) {
            Ok(Some(source)) => {
                config = Some((path, source));
                break;
            }
            Ok(None) => (),
            Err(()) => return false,
        }
        directory = dir.parent();
    }
    let mut seen = Vec::new();
    let mut explicit_bundler_resolution = false;
    let mut module_defaults_to_bundler = None;
    while let Some((path, source)) = config {
        if seen.len() == 16 || seen.contains(&path) {
            return false;
        }
        seen.push(path.clone());
        let Ok(value) = serde_json::from_str::<Value>(&source) else {
            return false;
        };
        let Some(object) = value.as_object() else {
            return false;
        };
        if object.contains_key("references") {
            return false;
        }
        if let Some(options) = object.get("compilerOptions") {
            let Some(options) = options.as_object() else {
                return false;
            };
            if workspace_needs_compiler_mode {
                // Validate explicit modes below. The closest module setting
                // supplies the default when no resolution mode was configured.
                explicit_bundler_resolution |= options.contains_key("moduleResolution");
                if module_defaults_to_bundler.is_none() {
                    module_defaults_to_bundler = options.get("module").map(|mode| {
                        mode.as_str()
                            .is_some_and(|mode| mode.eq_ignore_ascii_case("preserve"))
                    });
                }
            }
            if [
                "moduleSuffixes",
                "rootDirs",
                "customConditions",
                "allowArbitraryExtensions",
                "rewriteRelativeImportExtensions",
            ]
            .iter()
            .any(|key| options.contains_key(*key))
                || workspace_specifier.is_some_and(|specifier| {
                    options.contains_key("baseUrl")
                        || options
                            .get("resolvePackageJsonExports")
                            .is_some_and(|value| value.as_bool() != Some(true))
                        || options.get("paths").is_some_and(|paths| {
                            paths.as_object().is_none_or(|paths| {
                                paths.keys().any(|pattern| match pattern.split_once('*') {
                                    None => pattern == specifier,
                                    Some((prefix, suffix)) => {
                                        suffix.contains('*')
                                            || specifier
                                                .strip_prefix(prefix)
                                                .is_some_and(|rest| rest.ends_with(suffix))
                                    }
                                })
                            })
                        })
                })
                || options.get("moduleResolution").is_some_and(|v| {
                    !v.as_str()
                        .is_some_and(|s| s.eq_ignore_ascii_case("bundler"))
                })
            {
                return false;
            }
        }
        config = match object.get("extends") {
            None => None,
            Some(Value::String(base)) if base.starts_with("./") || base.starts_with("../") => {
                let Some(mut next) = target_path(&path, base) else {
                    return false;
                };
                if next.extension().is_none() {
                    next.set_extension("json");
                }
                let Ok(Some(source)) = read(&next) else {
                    return false;
                };
                Some((next, source))
            }
            _ => return false,
        };
    }
    !workspace_needs_compiler_mode
        || explicit_bundler_resolution
        || module_defaults_to_bundler == Some(true)
}

struct NamedImport<'source> {
    site: ByteSpan,
    original: &'source str,
    specifier: Option<Cow<'source, str>>,
}

pub(crate) fn import_tree(path: &Path, source: &str) -> io::Result<Tree> {
    use crate::declarations;

    let invalid = || io::Error::other("unsupported or invalid import source");
    if !matches!(
        path.extension().and_then(|ext| ext.to_str()),
        Some("ts" | "tsx")
    ) {
        return Err(invalid());
    }
    let syntax = declarations::source_type(path).ok_or_else(invalid)?;
    let tree = declarations::parse_javascript(source, syntax).ok_or_else(invalid)?;
    #[cfg(test)]
    TEST_PARSE_COUNTS.with(|counts| {
        *counts.borrow_mut().entry(path.to_path_buf()).or_default() += 1;
    });
    Ok(tree)
}

fn named_import<'source, 'tree>(
    root: Node<'tree>,
    source: &'source str,
    name: &str,
) -> io::Result<Option<(NamedImport<'source>, Node<'tree>, bool)>> {
    use crate::declarations;

    let is_type_only = |node: Node<'tree>| {
        node.children(&mut node.walk())
            .any(|child| child.kind() == "type")
    };
    let mut matched = None;
    for statement in root
        .named_children(&mut root.walk())
        .filter(|node| node.kind() == "import_statement")
    {
        let Some(token) = statement.child_by_field_name("source") else {
            continue;
        };
        let Some(named) = statement
            .named_children(&mut statement.walk())
            .find(|node| node.kind() == "import_clause")
            .and_then(|clause| {
                clause
                    .named_children(&mut clause.walk())
                    .find(|node| node.kind() == "named_imports")
            })
        else {
            continue;
        };
        for binding in named
            .named_children(&mut named.walk())
            .filter(|node| node.kind() == "import_specifier")
        {
            let Some(original) = binding.child_by_field_name("name") else {
                continue;
            };
            let local = binding.child_by_field_name("alias").unwrap_or(original);
            if source.get(local.byte_range()) != Some(name) {
                continue;
            }
            let start = u32::try_from(statement.start_byte()).map_err(io::Error::other)?;
            let end = u32::try_from(statement.end_byte()).map_err(io::Error::other)?;
            let selected = NamedImport {
                site: ByteSpan::new(start, end),
                original: &source[original.byte_range()],
                specifier: declarations::module_specifier(&source[token.byte_range()]),
            };
            let type_only = is_type_only(statement) || is_type_only(binding);
            if matched.replace((selected, local, type_only)).is_some() {
                return Ok(None);
            }
        }
    }
    Ok(matched)
}

pub(crate) fn follow(root: &Path, path: &Path, name: &str) -> io::Result<Value> {
    follow_at(root, path, name, None)
}

pub(crate) fn follow_at(
    root: &Path,
    path: &Path,
    name: &str,
    use_line: Option<usize>,
) -> io::Result<Value> {
    resolve(root, path, name, use_line, use_line.is_some())
}

pub(crate) fn resolve(
    root: &Path,
    path: &Path,
    name: &str,
    use_line: Option<usize>,
    include_return: bool,
) -> io::Result<Value> {
    resolve_member(
        root,
        path,
        ImportRequest {
            name,
            use_line,
            include_return,
            member: None,
            required_properties: &[],
        },
        None,
    )
}

pub(crate) struct ImportRequest<'a> {
    pub name: &'a str,
    pub use_line: Option<usize>,
    pub include_return: bool,
    pub member: Option<&'a str>,
    pub required_properties: &'a [&'a str],
}

pub(crate) fn resolve_member(
    root: &Path,
    path: &Path,
    request: ImportRequest<'_>,
    parsed_caller: Option<(&str, Node<'_>)>,
) -> io::Result<Value> {
    let paths = walker::discover(root)?;
    if !paths.iter().any(|p| p == path) {
        return Err(io::Error::new(
            io::ErrorKind::NotFound,
            "import source is not eligible",
        ));
    }
    let caller_source = search::read_source(root, path)
        .ok_or_else(|| io::Error::other("cannot read import source"))?;
    let tree;
    let root_node = match parsed_caller {
        Some((source, root_node)) if source == caller_source => root_node,
        Some(_) => return Ok(json!({"status":"unresolved","reason":"import source changed"})),
        None => {
            tree = import_tree(path, &caller_source)?;
            tree.root_node()
        }
    };
    let source = caller_source.as_str();
    let ImportRequest {
        name,
        use_line,
        include_return,
        member,
        required_properties,
    } = request;
    let missing = || json!({"status":"unresolved","reason":"import not uniquely found"});
    let Some((selected, binding, type_only)) = named_import(root_node, source, name)? else {
        return Ok(missing());
    };
    let use_site = if let Some(line) = use_line {
        let Some(span) = (!type_only)
            .then(|| use_site::unique_use(root_node, binding, source, name, line))
            .flatten()
        else {
            return Ok(json!({
                "status":"unresolved",
                "reason":"use site does not uniquely confirm this import"
            }));
        };
        Some(endpoint(path, source, span))
    } else {
        None
    };
    let original = selected.original;
    let import = endpoint(path, source, selected.site);
    let unresolved = || json!({"status":"unresolved","kind":"import","import":import,"reason":"destination not uniquely confirmed"});
    let Some(base) = selected
        .specifier
        .as_deref()
        .and_then(|specifier| target_path(path, specifier))
    else {
        return Ok(unresolved());
    };
    let inferred = inferred_module(&base);
    let Some(destination) = resolve_module_file(root, path, base, |p| paths.iter().any(|q| q == p))
    else {
        return Ok(unresolved());
    };
    let destination = &destination;
    let Some(target) = search::read_source(root, destination) else {
        return Ok(unresolved());
    };
    if use_site.is_some()
        && (crate::declarations::source_type(destination)
            .is_some_and(|syntax| syntax.is_typescript_definition())
            || (inferred && !has_unique_filename(&root.join(destination))))
    {
        return Ok(unresolved());
    }
    let Ok(target_tree) = import_tree(destination, &target) else {
        return Ok(unresolved());
    };
    let mut entries = 4096usize;
    let mut unique_reexport_source = |path: &Path| {
        check_unique_filename(&root.join(path), || {
            entries = entries
                .checked_sub(1)
                .ok_or("re-export directory entry budget")?;
            Ok(())
        })
        .unwrap_or(false)
    };
    let hop = match named_reexport(
        root,
        destination,
        &target,
        &target_tree,
        original,
        |candidate| paths.iter().any(|path| path == candidate),
        &mut unique_reexport_source,
    ) {
        Ok(Some(hop))
            if type_only
                || path == destination
                || hop.path == path
                || (use_site.is_none() && inferred && !unique_reexport_source(destination)) =>
        {
            return Ok(unresolved());
        }
        Ok(hop) => hop,
        Err(()) => return Ok(unresolved()),
    };
    let linked_source = if let Some(hop) = &hop {
        let Some(source) = search::read_source(root, &hop.path) else {
            return Ok(unresolved());
        };
        let Ok(tree) = import_tree(&hop.path, &source) else {
            return Ok(unresolved());
        };
        if !is_direct_reexport_destination(&tree, &source, &hop.name) {
            return Ok(unresolved());
        }
        Some((source, tree))
    } else {
        None
    };
    let first_module = destination;
    let first_source = &target;
    let (destination, target, target_tree, name) = match (&hop, &linked_source) {
        (Some(hop), Some((source, tree))) => (&hop.path, source, tree, hop.name.as_str()),
        _ => (destination, &target, &target_tree, original),
    };
    let target_root = target_tree.root_node();
    let Some(selected) = destination::find(
        target_root,
        target,
        name,
        use_site.is_some() || hop.is_some(),
    ) else {
        return Ok(unresolved());
    };
    if hop.is_some()
        && !matches!(
            selected.declaration.kind(),
            "function_declaration" | "generator_function_declaration"
        )
    {
        return Ok(unresolved());
    }
    let span = selected.span;
    let returned = include_return
        .then(|| {
            returned_object::find(
                target_root,
                selected.declaration,
                target,
                member,
                required_properties,
            )
        })
        .flatten();
    if search::read_source(root, path).as_deref() != Some(source)
        || search::read_source(root, destination).as_deref() != Some(target)
        || (hop.is_some()
            && search::read_source(root, first_module).as_deref() != Some(first_source))
    {
        return Ok(unresolved());
    }
    let mut result = json!({"status":"resolved","kind":"import","import":import,"destination":endpoint(destination, target, span)});
    if let Some(hop) = &hop {
        result["reexport"] = endpoint(first_module, first_source, hop.span);
    }
    if let Some(use_site) = use_site {
        result["use_site"] = use_site;
    }
    if let Some(returned) = returned {
        result["returned_object"] = json!({"import": result["import"], "return": endpoint(destination, target, returned.span)});
        if let (Some(member), Some((name, span))) = (member, returned.member) {
            let symbol_id = format!(
                "{}::{name}#function@{}:{}:{}",
                destination.display(),
                span.start,
                span.end,
                source_identity(root, destination, target)
            );
            let mut target = EndpointLookup::new(destination, target).coordinates(span);
            if symbol_id.len() <= 1024 {
                target["symbol_id"] = json!(symbol_id);
            }
            target["member"] = json!(member);
            target["name"] = json!(name);
            result["returned_object"]["member_target"] = target;
        }
    }
    Ok(result)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cached_endpoints_preserve_bytes_and_lines() {
        let source = "é\r\nalpha\nβ\r\nend";
        let path = std::path::Path::new("first.ts");
        let mut lookup = super::EndpointLookup::new(path, source);
        for (start, end, first, last, excerpt) in [
            (10, 14, 3, 4, "β\r\n"),
            (9, 10, 2, 3, "\n"),
            (4, 14, 2, 4, "alpha\nβ\r\n"),
            (4, 9, 2, 2, "alpha"),
            (3, 4, 1, 2, "\n"),
            (14, 17, 4, 4, "end"),
        ] {
            let value = lookup.endpoint(super::ByteSpan::new(start, end));
            assert_eq!(value["path"], "first.ts");
            assert_eq!(value["start_line"], first);
            assert_eq!(value["end_line"], last);
            assert_eq!(value["start_byte"], start);
            assert_eq!(value["end_byte"], end);
            assert_eq!(value["excerpt"], excerpt);
        }
        let mut other = super::EndpointLookup::new(std::path::Path::new("other.ts"), "ø\nZ");
        let value = other.endpoint(super::ByteSpan::new(3, 4));
        assert_eq!(value["path"], "other.ts");
        assert_eq!(value["start_line"], 2);
        assert_eq!(value["excerpt"], "Z");
    }

    #[test]
    fn parses_implicit_ambient_exports_in_declaration_files() {
        let source = "export const target: number;";
        assert!(import_tree(Path::new("types.d.ts"), source).is_ok());
        assert!(import_tree(Path::new("runtime.ts"), source).is_err());
    }

    #[test]
    fn follows_asset_declarations_only_for_import_navigation() -> io::Result<()> {
        let fixture = tempfile::tempdir()?;
        let root = fixture.path().canonicalize()?;
        std::fs::create_dir(root.join(".git"))?;
        let path = Path::new("Control.ts");
        std::fs::write(
            root.join(path),
            "import { flip } from './types.d.css.ts';\nflip();",
        )?;
        std::fs::write(
            root.join("types.d.css.ts"),
            "export const flip: () => void;",
        )?;
        let import = follow(&root, path, "flip")?;
        let runtime = follow_at(&root, path, "flip", Some(2))?;
        fixture.close()?;
        assert_eq!(import["destination"]["path"], "types.d.css.ts");
        assert_eq!(import["destination"]["excerpt"], "flip: () => void");
        assert_eq!(runtime["status"], "unresolved");
        Ok(())
    }

    #[test]
    fn follows_handler_at_use_after_retarget() -> io::Result<()> {
        let fixture = tempfile::tempdir()?;
        let root = fixture.path().canonicalize()?;
        std::fs::create_dir(root.join(".git"))?;
        let path = Path::new("Control.tsx");
        for (module, value) in [("before", "false"), ("after", "true")] {
            let code = format!("export function change() {{ setPressed({value}); }}");
            std::fs::write(root.join(format!("{module}.ts")), &code)?;
            let source = format!(
                "// café\r\nimport {{ change as flip }} from './{module}';\r\nexport function Control() {{ return <button onClick={{flip}}>Bass</button>; }}"
            );
            std::fs::write(root.join(path), &source)?;
            let found = follow_at(&root, path, "flip", Some(3))?;
            assert_eq!(
                found["use_site"]["start_byte"],
                source
                    .rfind("flip")
                    .ok_or_else(|| io::Error::other("missing fixture name"))?
            );
            assert_eq!(found["use_site"]["excerpt"], "flip");
            assert_eq!(found["destination"]["path"], format!("{module}.ts"));
            assert_eq!(found["destination"]["excerpt"], &code["export ".len()..]);
            assert_eq!(
                follow_at(&root, path, "flip", Some(2))?["status"],
                "unresolved"
            );
            let siblings = format!(
                "{source}\r\nfunction Second({{ flip }}) {{\r\n  return <button onClick={{flip}}/>;\r\n}}"
            );
            std::fs::write(root.join(path), siblings)?;
            assert_eq!(follow_at(&root, path, "flip", Some(3))?, found);
            assert_eq!(
                follow_at(&root, path, "flip", Some(5))?["status"],
                "unresolved"
            );
            std::fs::write(root.join(path), &source)?;
            let competing = root.join(format!("{module}.js"));
            std::fs::write(&competing, "export function change() { different(); }")?;
            assert_eq!(
                follow_at(&root, path, "flip", Some(3))?["status"],
                "unresolved"
            );
            assert_eq!(follow(&root, path, "flip")?["status"], "resolved");
            std::fs::remove_file(competing)?;
            let type_read = format!("{source}\ntype Handler = typeof flip;");
            std::fs::write(root.join(path), type_read)?;
            assert_eq!(
                follow_at(&root, path, "flip", Some(3))?["status"],
                "resolved"
            );
            for unsupported in [
                source.replace("Control()", "Control({ flip })"),
                source.replace("import {", "import type {"),
                source.replace("onClick={flip}", "onClick={flip} onFocus={flip}"),
                source.replace("onClick={flip}", r"onClick={flip} onFocus={fl\u0069p}"),
            ] {
                std::fs::write(root.join(path), unsupported)?;
                assert_eq!(
                    follow_at(&root, path, "flip", Some(3))?["status"],
                    "unresolved"
                );
            }
        }
        fixture.close()
    }
}
