//! Exact source-spelling lookup of named TS and TSX declarations.
use crate::search::{Hit, MAX_EXCERPT, SearchResult, read_source};
use crate::walker;
use globset::GlobMatcher;
use std::{io, path::Path};
use tree_sitter::{Node, Parser};

fn declaration_name(node: Node<'_>) -> Option<Node<'_>> {
    match node.kind() {
        "function_declaration"
        | "generator_function_declaration"
        | "function_signature"
        | "method_definition"
        | "method_signature"
        | "class_declaration"
        | "abstract_class_declaration"
        | "interface_declaration"
        | "type_alias_declaration"
        | "enum_declaration"
        | "variable_declarator" => node.child_by_field_name("name").filter(|name| {
            matches!(
                name.kind(),
                "identifier"
                    | "type_identifier"
                    | "property_identifier"
                    | "private_property_identifier"
            )
        }),
        _ => None,
    }
}

pub(crate) fn search(
    root: &Path,
    name: &str,
    limit: usize,
    include: Option<&GlobMatcher>,
    select: bool,
) -> io::Result<SearchResult> {
    let mut parser = Parser::new();
    let ts = tree_sitter_typescript::LANGUAGE_TYPESCRIPT.into();
    let tsx = tree_sitter_typescript::LANGUAGE_TSX.into();
    let mut paths = walker::discover(root)?;
    paths.sort_unstable();
    let mut result = SearchResult {
        hits: Vec::new(),
        partial: false,
    };
    for path in paths {
        if path.to_str().is_none() {
            result.partial = true;
            continue;
        }
        if include.is_some_and(|pattern| !pattern.is_match(&path)) {
            continue;
        }
        let Some(ext) = path.extension().and_then(|ext| ext.to_str()) else {
            continue;
        };
        let language = if ext.eq_ignore_ascii_case("tsx") {
            &tsx
        } else if ["ts", "cts", "mts"]
            .iter()
            .any(|value| ext.eq_ignore_ascii_case(value))
        {
            &ts
        } else {
            continue;
        };
        let Some(source) = read_source(root, &path) else {
            result.partial = true;
            continue;
        };
        parser.set_language(language).map_err(io::Error::other)?;
        let Some(tree) = parser.parse(&source, None) else {
            result.partial = true;
            continue;
        };
        if tree.root_node().has_error() {
            result.partial = true;
            continue;
        }
        if !source.contains(name) {
            continue;
        }
        let previous = result.hits.len();
        let mut cursor = tree.walk();
        'walk: loop {
            let node = cursor.node();
            if declaration_name(node).is_some_and(|n| source.get(n.byte_range()) == Some(name)) {
                let bytes = node.byte_range();
                if bytes.len() > MAX_EXCERPT {
                    result.partial = true;
                } else if result.hits.len() < limit {
                    let text = &source[bytes.clone()];
                    let first = node.start_position().row + 1;
                    result.hits.push(Hit {
                        snapshot: None,
                        path: path.clone(),
                        first,
                        last: first + text.lines().count() - 1,
                        bytes,
                        text: text.to_owned(),
                    });
                }
            }
            if cursor.goto_first_child() {
                continue;
            }
            while !cursor.goto_next_sibling() {
                if !cursor.goto_parent() {
                    break 'walk;
                }
            }
        }
        if result.hits.len() > previous {
            if read_source(root, &path).as_deref() != Some(&source) {
                result.hits.truncate(previous);
                result.partial = true;
            } else if select {
                let snapshot: std::sync::Arc<str> = source.into();
                for hit in &mut result.hits[previous..] {
                    hit.snapshot = Some(snapshot.clone());
                }
            }
        }
    }
    Ok(result)
}

#[cfg(test)]
mod tests {
    use super::*;
    use proptest::prelude::*;
    use proptest::test_runner::{Config, TestRunner};
    use std::fs;

    #[test]
    fn generated_bindings_recover_the_exact_live_bytes() -> Result<(), Box<dyn std::error::Error>> {
        let directory =
            std::env::temp_dir().join(format!("astrograph-bindings-{}", std::process::id()));
        fs::create_dir(&directory)?;
        let root = directory.canonicalize()?;
        let cases = (1usize..15, "[a-z]{1,10}", prop::bool::ANY, prop::bool::ANY);
        let result = TestRunner::new(Config {
            cases: 32,
            ..Config::default()
        })
        .run(&cases, |(padding, suffix, crlf, jsx)| {
            let newline = if crlf { "\r\n" } else { "\n" };
            let prefix = format!("// café 梨 🍐{newline}").repeat(padding);
            let name = format!("choose_{suffix}");
            let value = if jsx { "<button/>" } else { "42" };
            let binding = format!("{name} = () => {{{newline}  return {value};{newline}}}");
            let source = format!("{prefix}export const {binding};{newline}");
            let path = root.join(if jsx { "picker.tsx" } else { "picker.ts" });
            fs::write(&path, &source)?;
            let found = search(&root, &name, 2, None, false)?;
            fs::remove_file(path)?;
            prop_assert!(!found.partial);
            prop_assert_eq!(found.hits.len(), 1);
            let hit = &found.hits[0];
            let start = prefix.len() + "export const ".len();
            prop_assert_eq!(hit.bytes.clone(), start..start + binding.len());
            prop_assert_eq!(&hit.text, &binding);
            prop_assert_eq!((hit.first, hit.last), (padding + 1, padding + 3));
            Ok(())
        });
        fs::remove_dir_all(directory)?;
        result?;
        Ok(())
    }
}
