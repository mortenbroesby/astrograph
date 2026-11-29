//! Exact source-spelling lookup of named TS and TSX declarations.
use crate::search::{Hit, MAX_EXCERPT, PendingSource, SearchResult, read_source};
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

#[derive(serde::Serialize, serde::Deserialize)]
pub(crate) struct Declaration {
    name: std::ops::Range<usize>,
    span: std::ops::Range<usize>,
    first_line: usize,
}

// None records incomplete syntax coverage, including on a warm lookup.
pub(crate) type Declarations = Option<Vec<Declaration>>;

fn extract(parser: &mut Parser, source: &str, collect_spans: bool) -> Declarations {
    let tree = parser.parse(source, None)?;
    if tree.root_node().has_error() {
        return None;
    }
    let mut records = Vec::new();
    if !collect_spans {
        return Some(records);
    }
    let mut cursor = tree.walk();
    'walk: loop {
        let node = cursor.node();
        if let Some(binding) = declaration_name(node) {
            records.push(Declaration {
                name: binding.byte_range(),
                span: node.byte_range(),
                first_line: node.start_position().row + 1,
            });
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
    Some(records)
}

pub(crate) fn populate(index: &crate::index::Index, parser: &mut Parser, source: &str, tsx: bool) {
    let grammar = if tsx {
        tree_sitter_typescript::LANGUAGE_TSX
    } else {
        tree_sitter_typescript::LANGUAGE_TYPESCRIPT
    };
    if parser.set_language(&grammar.into()).is_ok() {
        index.write(&index.key(tsx, source), &extract(parser, source, true));
    }
}

pub(crate) fn search(
    root: &Path,
    name: &str,
    limit: usize,
    include: Option<&GlobMatcher>,
    select: bool,
    warmup: &mut crate::search::Warmup,
) -> io::Result<SearchResult> {
    let mut parser = Parser::new();
    let enabled = crate::index::enabled();
    let index = crate::index::Index::declarations(root, false);
    let mut parsed = 0usize;
    let mut reused = 0usize;
    let ts = tree_sitter_typescript::LANGUAGE_TYPESCRIPT.into();
    let tsx = tree_sitter_typescript::LANGUAGE_TSX.into();
    let mut paths = walker::discover(root)?;
    paths.sort_unstable();
    let mut result = SearchResult {
        hits: Vec::new(),
        partial: false,
        occurrences_omitted: false,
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
        let entry = index
            .as_ref()
            .map(|db| (db, db.key(ext.eq_ignore_ascii_case("tsx"), &source)));
        let cached = entry.as_ref().and_then(|(db, key)| db.read(key));
        let populate = enabled && cached.is_none();
        let is_tsx = ext.eq_ignore_ascii_case("tsx");
        let records = if let Some(records) = cached {
            reused += 1;
            records
        } else {
            parser.set_language(language).map_err(io::Error::other)?;
            parsed += 1;
            let contains_name = source.contains(name);
            let records = extract(&mut parser, &source, contains_name);
            if !contains_name && records.is_some() {
                if populate {
                    warmup.retain(source.len(), || PendingSource::Declaration {
                        source,
                        tsx: is_tsx,
                    });
                }
                continue;
            }
            records
        };
        let Some(matches) = &records else {
            result.partial = true;
            if populate {
                warmup.retain(source.len(), || PendingSource::Extracted {
                    source,
                    tsx: is_tsx,
                    records: None,
                });
            }
            continue;
        };
        let previous = result.hits.len();
        for record in matches {
            if source.get(record.name.clone()) != Some(name) {
                continue;
            }
            let bytes = record.span.clone();
            if bytes.len() > MAX_EXCERPT {
                result.partial = true;
            } else if result.hits.len() < limit {
                let Some(text) = source.get(bytes.clone()) else {
                    result.partial = true;
                    continue;
                };
                let first = record.first_line;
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
        if result.hits.len() > previous {
            if read_source(root, &path).as_deref() != Some(&source) {
                result.hits.truncate(previous);
                result.partial = true;
            } else if select {
                let snapshot: std::sync::Arc<str> = source.as_str().into();
                for hit in &mut result.hits[previous..] {
                    hit.snapshot = Some(snapshot.clone());
                }
            }
        }
        if populate {
            let size = source.len() + matches.capacity() * std::mem::size_of::<Declaration>();
            warmup.retain(size, || PendingSource::Extracted {
                source,
                tsx: is_tsx,
                records,
            });
        }
    }
    if std::env::var_os("ASTROGRAPH_INDEX_STATS").as_deref() == Some(std::ffi::OsStr::new("1")) {
        eprintln!("astrograph declarations parsed={parsed} reused={reused}");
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
            let found = search(
                &root,
                &name,
                2,
                None,
                false,
                &mut crate::search::Warmup::default(),
            )?;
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
