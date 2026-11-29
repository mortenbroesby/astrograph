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

pub(crate) fn follow(root: &Path, path: &Path, name: &str) -> io::Result<Value> {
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
    let (site, original, quoted) = &found[0];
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
    let candidates: Vec<_> = if base.extension().is_some() {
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
    Ok(
        json!({"status":"resolved","kind":"import","import":import,"destination":endpoint(destination, &target, matches[0])}),
    )
}
