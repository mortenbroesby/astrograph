//! Verify one direct named TypeScript import against current checkout bytes.
use crate::{search, walker};
use serde_json::{Value, json};
use std::{
    borrow::Cow,
    io,
    path::{Path, PathBuf},
};
mod destination;
mod returned_object;

use oxc_allocator::Allocator;
use oxc_ast::{
    AstKind,
    ast::{ImportDeclarationSpecifier, ImportSpecifier, Program, Statement},
};
use oxc_span::{GetSpan, SourceType, Span};

pub(crate) fn parse<'a>(arena: &'a Allocator, path: &Path, source: &'a str) -> Option<Program<'a>> {
    if !matches!(path.extension()?.to_str()?, "ts" | "tsx") {
        return None;
    }
    let filename = path.file_name()?.to_str()?.to_ascii_lowercase();
    let syntax = SourceType::from_path(filename).ok()?;
    let parsed = oxc_parser::Parser::new(arena, source, syntax).parse();
    (parsed.errors.is_empty() && !parsed.panicked).then_some(parsed.program)
}

pub(crate) fn endpoint(path: &Path, source: &str, span: Span) -> Value {
    let mut result = coordinates(path, source, span);
    result["excerpt"] = json!(span.source_text(source));
    result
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

fn coordinates(path: &Path, source: &str, span: Span) -> Value {
    let newlines = |s: &str| s.bytes().filter(|&b| b == b'\n').count();
    let first = 1 + newlines(&source[..span.start as usize]);
    let last = first + newlines(span.source_text(source));
    json!({"path":path,"start_line":first,"end_line":last,
        "start_byte":span.start,"end_byte":span.end})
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
    let mut directory = importer.parent();
    let mut config = None;
    while let Some(dir) = directory {
        let candidate = dir.join("tsconfig.json");
        match root.join(&candidate).symlink_metadata() {
            Ok(_) => {
                config = Some(candidate);
                break;
            }
            Err(error) if error.kind() == io::ErrorKind::NotFound => (),
            Err(_) => return false,
        }
        directory = dir.parent();
    }
    let mut seen = Vec::new();
    while let Some(path) = config {
        if seen.len() == 16 || seen.contains(&path) {
            return false;
        }
        seen.push(path.clone());
        let Some(source) = search::read_source(root, &path) else {
            return false;
        };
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
            if [
                "moduleSuffixes",
                "rootDirs",
                "customConditions",
                "allowArbitraryExtensions",
                "rewriteRelativeImportExtensions",
            ]
            .iter()
            .any(|key| options.contains_key(*key))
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
                Some(next)
            }
            _ => return false,
        };
    }
    true
}

struct NamedImport<'source> {
    site: Span,
    original: &'source str,
    specifier: Option<Cow<'source, str>>,
}

fn browse_import<'source>(
    path: &Path,
    source: &'source str,
    name: &str,
) -> io::Result<Option<NamedImport<'source>>> {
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
    let root = tree.root_node();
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
                site: Span::new(start, end),
                original: &source[original.byte_range()],
                specifier: declarations::module_specifier(&source[token.byte_range()]),
            };
            if matched.replace(selected).is_some() {
                return Ok(None);
            }
        }
    }
    Ok(matched)
}

fn unique_use<'a>(
    program: &'a Program<'a>,
    binding: &ImportSpecifier<'a>,
    source: &str,
    line: usize,
) -> Option<Span> {
    let mut starts = std::iter::once(0).chain(source.match_indices('\n').map(|(i, _)| i + 1));
    let start = starts.nth(line.checked_sub(1)?)?;
    let range = start..starts.next().unwrap_or(source.len());
    let analyzed = oxc_semantic::SemanticBuilder::new()
        .with_check_syntax_error(true)
        .build(program);
    if !analyzed.errors.is_empty() {
        return None;
    }
    let semantic = analyzed.semantic;
    let nodes = semantic.nodes();
    let mut matched = None;
    for node in nodes.iter() {
        let AstKind::IdentifierReference(id) = node.kind() else {
            continue;
        };
        if !range.contains(&(id.span.start as usize)) {
            continue;
        }
        let eligible = match nodes.parent_kind(node.id()) {
            AstKind::JSXExpressionContainer(_) => true,
            AstKind::CallExpression(call) => call.callee.span() == id.span,
            _ => false,
        };
        if !eligible {
            continue;
        }
        if id.span.source_text(source).contains('\\') {
            return None;
        }
        if id.name == binding.local.name && matched.replace(id).is_some() {
            return None;
        }
    }
    let id = matched?;
    let symbol = binding.local.symbol_id.get()?;
    (semantic
        .scoping()
        .get_reference(id.reference_id.get()?)
        .symbol_id()
        == Some(symbol))
    .then_some(id.span)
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
    resolve_member(root, path, name, use_line, include_return, None)
}

pub(crate) fn resolve_member(
    root: &Path,
    path: &Path,
    name: &str,
    use_line: Option<usize>,
    include_return: bool,
    member: Option<&str>,
) -> io::Result<Value> {
    let paths = walker::discover(root)?;
    if !paths.iter().any(|p| p == path) {
        return Err(io::Error::new(
            io::ErrorKind::NotFound,
            "import source is not eligible",
        ));
    }
    let source = search::read_source(root, path)
        .ok_or_else(|| io::Error::other("cannot read import source"))?;
    let missing = || json!({"status":"unresolved","reason":"import not uniquely found"});
    let browse = use_line.is_none() && !include_return;
    let (selected, use_site) = if browse {
        let Some(selected) = browse_import(path, &source, name)? else {
            return Ok(missing());
        };
        (selected, None)
    } else {
        let arena = Allocator::default();
        let program = parse(&arena, path, &source)
            .ok_or_else(|| io::Error::other("unsupported or invalid import source"))?;
        let mut found = None;
        for statement in &program.body {
            let Statement::ImportDeclaration(import) = statement else {
                continue;
            };
            for specifier in import.specifiers.iter().flatten() {
                if let ImportDeclarationSpecifier::ImportSpecifier(binding) = specifier
                    && binding.local.span.source_text(&source) == name
                    && found.replace((import, binding)).is_some()
                {
                    return Ok(missing());
                }
            }
        }
        let Some((site, binding)) = found else {
            return Ok(missing());
        };
        let use_site = if let Some(line) = use_line {
            let type_only = site.import_kind.is_type() || binding.import_kind.is_type();
            let Some(span) = (!type_only)
                .then(|| unique_use(&program, binding, &source, line))
                .flatten()
            else {
                return Ok(
                    json!({"status":"unresolved","reason":"use site does not uniquely confirm this import"}),
                );
            };
            Some(endpoint(path, &source, span))
        } else {
            None
        };
        let span = binding.imported.span();
        let selected = NamedImport {
            site: site.span,
            original: &source[span.start as usize..span.end as usize],
            specifier: Some(Cow::Owned(site.source.value.to_string())),
        };
        (selected, use_site)
    };
    let original = selected.original;
    let import = endpoint(path, &source, selected.site);
    let unresolved = || json!({"status":"unresolved","kind":"import","import":import,"reason":"destination not uniquely confirmed"});
    let Some(base) = selected
        .specifier
        .as_deref()
        .and_then(|specifier| target_path(path, specifier))
    else {
        return Ok(unresolved());
    };
    if !config_allows_lookup(root, path) {
        return Ok(unresolved());
    }
    let extensionless = base.extension().is_none();
    let candidates: Vec<_> = if !extensionless {
        vec![base]
    } else {
        vec![base.with_extension("ts"), base.with_extension("tsx")]
    };
    // An ignored or symlinked sibling can shadow an eligible module. Check
    // membership before reading and decline the link if resolution is unclear.
    let mut destination = None;
    for candidate in &candidates {
        match root.join(candidate).symlink_metadata() {
            Err(error) if error.kind() == io::ErrorKind::NotFound => continue,
            Ok(_) if destination.is_none() && paths.contains(candidate) => {
                destination = Some(candidate);
            }
            _ => return Ok(unresolved()),
        }
    }
    let Some(destination) = destination else {
        return Ok(unresolved());
    };
    let Some(target) = search::read_source(root, destination) else {
        return Ok(unresolved());
    };
    if use_site.is_some() && extensionless && !has_unique_filename(&root.join(destination)) {
        return Ok(unresolved());
    }
    let (span, returned) = if browse {
        let Some(span) = destination::find_browse(destination, &target, original) else {
            return Ok(unresolved());
        };
        (span, None)
    } else {
        let target_arena = Allocator::default();
        let Some(target_program) = parse(&target_arena, destination, &target) else {
            return Ok(unresolved());
        };
        let Some(span) = destination::find(&target_program, &target, original, use_site.is_some())
        else {
            return Ok(unresolved());
        };
        let returned = include_return
            .then(|| returned_object::find(&target_program, span, member))
            .flatten();
        (span, returned)
    };
    if search::read_source(root, path).as_deref() != Some(&source)
        || search::read_source(root, destination).as_deref() != Some(&target)
    {
        return Ok(unresolved());
    }
    let mut result = json!({"status":"resolved","kind":"import","import":import,"destination":endpoint(destination, &target, span)});
    if let Some(use_site) = use_site {
        result["use_site"] = use_site;
    }
    if let Some(returned) = returned {
        result["returned_object"] = json!({"import": result["import"], "return": endpoint(destination, &target, returned.span)});
        if let (Some(member), Some((name, span))) = (member, returned.member) {
            let symbol_id = format!(
                "{}::{name}#function@{}:{}:{}",
                destination.display(),
                span.start,
                span.end,
                source_identity(root, destination, &target)
            );
            let mut target = coordinates(destination, &target, span);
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
    fn parses_implicit_ambient_exports_in_declaration_files() {
        let arena = Allocator::default();
        let source = "export const target: number;";
        assert!(parse(&arena, Path::new("types.d.ts"), source).is_some());
        assert!(parse(&arena, Path::new("runtime.ts"), source).is_none());
    }

    #[test]
    fn follows_asset_declarations_only_for_import_navigation() -> io::Result<()> {
        let root =
            std::env::temp_dir().join(format!("astrograph-asset-import-{}", std::process::id()));
        std::fs::create_dir(&root)?;
        let root = root.canonicalize()?;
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
        std::fs::remove_dir_all(&root)?;
        assert_eq!(import["destination"]["path"], "types.d.css.ts");
        assert_eq!(import["destination"]["excerpt"], "flip: () => void");
        assert_eq!(runtime["status"], "unresolved");
        Ok(())
    }

    #[test]
    fn follows_handler_at_use_after_retarget() -> io::Result<()> {
        let root =
            std::env::temp_dir().join(format!("astrograph-handler-use-{}", std::process::id()));
        std::fs::create_dir(&root)?;
        let root = root.canonicalize()?;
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
        std::fs::remove_dir_all(root)
    }
}
