//! Verify one direct named TypeScript import against current checkout bytes.
use crate::{search, walker};
use serde_json::{Value, json};
use std::{
    io,
    path::{Path, PathBuf},
};
use tree_sitter::{Node, Parser};

fn parse(path: &Path, source: &str) -> Option<tree_sitter::Tree> {
    let language = match path.extension()?.to_str()? {
        "ts" => tree_sitter_typescript::LANGUAGE_TYPESCRIPT,
        "tsx" => tree_sitter_typescript::LANGUAGE_TSX,
        _ => return None,
    };
    let mut parser = Parser::new();
    parser.set_language(&language.into()).ok()?;
    let tree = parser.parse(source, None)?;
    (!tree.root_node().has_error()).then_some(tree)
}

fn endpoint(path: &Path, source: &str, node: Node<'_>) -> Value {
    let range = node.byte_range();
    json!({"path":path,"start_line":node.start_position().row+1,"end_line":node.end_position().row+1,
        "start_byte":range.start,"end_byte":range.end,"excerpt":&source[range]})
}

fn target_path(importer: &Path, specifier: &str) -> Option<PathBuf> {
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
fn has_unique_filename(path: &Path) -> bool {
    let (Some(parent), Some(stem)) = (path.parent(), path.file_stem()) else {
        return false;
    };
    let Ok(mut entries) = std::fs::read_dir(parent) else {
        return false;
    };
    entries.all(|entry| {
        let Ok(entry) = entry else { return false };
        let other = entry.path();
        other == path
            || !(other
                .file_name()
                .is_some_and(|n| n.eq_ignore_ascii_case(stem))
                || other
                    .file_stem()
                    .is_some_and(|n| n.eq_ignore_ascii_case(stem)))
    })
}

// Only plain, local JSON configurations with settings compatible with this
// direct-file lookup can establish a binding. Never follow a config outside
// the checkout or through a symlink; read_source also bounds each read.
fn config_allows_lookup(root: &Path, importer: &Path) -> bool {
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

// Tree-sitter selects the single eligible use on the requested line. Oxc
// confirms that its byte span refers to this exact import binding.
fn unique_use<'a>(
    root: Node<'a>,
    binding: Node<'a>,
    path: &Path,
    source: &str,
    name: &str,
    line: usize,
) -> Option<Node<'a>> {
    let mut matched = None;
    let mut pending = vec![root];
    let mut cursor = root.walk();
    while let Some(node) = pending.pop() {
        if line <= node.start_position().row || line > node.end_position().row + 1 {
            continue;
        }
        if node.kind() == "identifier" {
            let parent = node.parent()?;
            let eligible = parent.kind() == "jsx_expression"
                || parent.kind() == "call_expression"
                    && parent.child_by_field_name("function") == Some(node);
            let spelling = &source[node.byte_range()];
            // An escaped identifier can denote the same name on this line.
            // A line-only request cannot distinguish those two uses.
            if eligible && spelling.contains('\\') {
                return None;
            }
            if eligible && spelling == name && matched.replace(node).is_some() {
                return None;
            }
        }
        pending.extend(node.named_children(&mut cursor));
    }
    let use_node = matched?;
    let arena = oxc_allocator::Allocator::default();
    let syntax = oxc_span::SourceType::from_path(path).ok()?;
    let parsed = oxc_parser::Parser::new(&arena, source, syntax).parse();
    if !parsed.errors.is_empty() || parsed.panicked {
        return None;
    }
    let analyzed = oxc_semantic::SemanticBuilder::new()
        .with_check_syntax_error(true)
        .build(&parsed.program);
    if !analyzed.errors.is_empty() {
        return None;
    }
    let semantic = analyzed.semantic;
    let scope = semantic.scoping();
    let symbol = scope.symbol_ids().find(|&id| {
        scope.symbol_name(id) == name
            && scope.symbol_span(id).start as usize == binding.start_byte()
            && scope.symbol_span(id).end as usize == binding.end_byte()
    })?;
    scope
        .get_resolved_references(symbol)
        .any(|reference| {
            let span = semantic.reference_span(reference);
            span.start as usize == use_node.start_byte() && span.end as usize == use_node.end_byte()
        })
        .then_some(use_node)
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
    let paths = walker::discover(root)?;
    if !paths.iter().any(|p| p == path) {
        return Err(io::Error::new(
            io::ErrorKind::NotFound,
            "import source is not eligible",
        ));
    }
    let source = search::read_source(root, path)
        .ok_or_else(|| io::Error::other("cannot read import source"))?;
    let tree = parse(path, &source)
        .ok_or_else(|| io::Error::other("unsupported or invalid import source"))?;
    let mut found = Vec::new();
    let mut cursor = tree.root_node().walk();
    for statement in tree
        .root_node()
        .named_children(&mut cursor)
        .filter(|n| n.kind() == "import_statement")
    {
        let Some(module) = statement.child_by_field_name("source") else {
            continue;
        };
        let mut walk = statement.walk();
        let mut stack = vec![statement];
        while let Some(node) = stack.pop() {
            if node.kind() == "import_specifier" {
                let Some(original) = node.child_by_field_name("name") else {
                    continue;
                };
                let local = node.child_by_field_name("alias").unwrap_or(original);
                if &source[local.byte_range()] == name {
                    found.push((
                        statement,
                        local,
                        source[original.byte_range()].to_owned(),
                        source[module.byte_range()].to_owned(),
                    ));
                }
            } else {
                stack.extend(node.named_children(&mut walk));
            }
        }
    }
    if found.len() != 1 {
        return Ok(json!({"status":"unresolved","reason":"import not uniquely found"}));
    }
    let (site, local, original, quoted) = &found[0];
    let use_site = if let Some(line) = use_line {
        let type_only = [Some(*site), local.parent()]
            .into_iter()
            .flatten()
            .any(|n| {
                let mut cursor = n.walk();
                n.children(&mut cursor).any(|token| token.kind() == "type")
            });
        let Some(node) =
            unique_use(tree.root_node(), *local, path, &source, name, line).filter(|_| !type_only)
        else {
            return Ok(
                json!({"status":"unresolved","reason":"use site does not uniquely confirm this import"}),
            );
        };
        Some(endpoint(path, &source, node))
    } else {
        None
    };
    let import = endpoint(path, &source, *site);
    let unresolved = || json!({"status":"unresolved","kind":"import","import":import,"reason":"destination not uniquely confirmed"});
    let Some(specifier) = quoted
        .strip_prefix('\'')
        .and_then(|s| s.strip_suffix('\''))
        .or_else(|| quoted.strip_prefix('"').and_then(|s| s.strip_suffix('"')))
    else {
        return Ok(unresolved());
    };
    let Some(base) = target_path(path, specifier) else {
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
    if use_site.is_some()
        && (destination.to_string_lossy().ends_with(".d.ts")
            || extensionless && !has_unique_filename(&root.join(destination)))
    {
        return Ok(unresolved());
    }
    let Some(tree) = parse(destination, &target) else {
        return Ok(unresolved());
    };
    let mut cursor = tree.root_node().walk();
    let mut matches = Vec::new();
    for export in tree
        .root_node()
        .named_children(&mut cursor)
        .filter(|n| n.kind() == "export_statement")
    {
        let mut tokens = export.walk();
        if export
            .children(&mut tokens)
            .any(|child| child.kind() == "default")
        {
            continue;
        }
        let Some(declaration) = export.child_by_field_name("declaration") else {
            continue;
        };
        if let Some(binding) = declaration.child_by_field_name("name") {
            if &target[binding.byte_range()] == original {
                matches.push(declaration);
            }
        } else if matches!(
            declaration.kind(),
            "lexical_declaration" | "variable_declaration"
        ) {
            let mut children = declaration.walk();
            for binding in declaration
                .named_children(&mut children)
                .filter(|n| n.kind() == "variable_declarator")
            {
                if binding
                    .child_by_field_name("name")
                    .is_some_and(|n| &target[n.byte_range()] == original)
                {
                    matches.push(binding);
                }
            }
        }
    }
    if matches.len() != 1
        || search::read_source(root, path).as_deref() != Some(&source)
        || search::read_source(root, destination).as_deref() != Some(&target)
    {
        return Ok(unresolved());
    }
    let destination_node = matches[0];
    let mut result = json!({"status":"resolved","kind":"import","import":import,"destination":endpoint(destination, &target, destination_node)});
    if let Some(use_site) = use_site {
        if !matches!(
            destination_node.kind(),
            "function_declaration" | "generator_function_declaration" | "variable_declarator"
        ) {
            return Ok(unresolved());
        }
        result["use_site"] = use_site;
    }
    Ok(result)
}

#[cfg(test)]
mod tests {
    use super::*;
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
