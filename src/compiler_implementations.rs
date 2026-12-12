//! Exact direct C# interface implementations in an explicitly prepared project.
// Build on the prepared reference loader and position conversion.
use crate::{
    compiler_references::{
        PREPARED_POSITION_ENCODING, line_starts, occurrence_span, open_prepared_project, relative,
    },
    local_import, response,
};
use scip::types::{Document, Occurrence, descriptor::Suffix};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    ops::Range,
    path::Path,
};
use tree_sitter::{Node, Tree};

fn csharp_tree(source: &str) -> Option<Tree> {
    let mut parser = tree_sitter::Parser::new();
    parser
        .set_language(&tree_sitter_c_sharp::LANGUAGE.into())
        .ok()?;
    let tree = parser.parse(source, None)?;
    (!tree.root_node().has_error()).then_some(tree)
}

fn declaration_nodes<'a>(tree: &'a Tree, kind: &str) -> Vec<Node<'a>> {
    let mut result = Vec::new();
    let mut cursor = tree.walk();
    loop {
        if cursor.node().kind() == kind {
            result.push(cursor.node());
        }
        if cursor.goto_first_child() {
            continue;
        }
        while !cursor.goto_next_sibling() {
            if !cursor.goto_parent() {
                return result;
            }
        }
    }
}

fn type_name(symbol: &str) -> Option<String> {
    let parsed = scip::symbol::parse_symbol(symbol).ok()?;
    let descriptor = parsed.descriptors.last()?;
    (descriptor.suffix.enum_value().ok()? == Suffix::Type).then(|| descriptor.name.clone())
}

fn selected_interface<'a>(
    document: &'a Document,
    source: &str,
    name: &str,
) -> Result<(&'a str, Range<usize>), &'static str> {
    let tree = csharp_tree(source).ok_or("cannot parse current C# interface source")?;
    let mut names = declaration_nodes(&tree, "interface_declaration")
        .into_iter()
        .filter_map(|node| node.child_by_field_name("name"))
        .filter(|node| source.get(node.byte_range()) == Some(name));
    let name_node = names
        .next()
        .ok_or("selected interface declaration is unavailable")?;
    if names.next().is_some() {
        return Err("selected interface declaration is ambiguous");
    }
    let range = name_node.byte_range();
    let starts = line_starts(source);
    let mut bindings = document.occurrences.iter().filter(|row| {
        row.symbol_roles & 1 != 0
            && type_name(&row.symbol).as_deref() == Some(name)
            && occurrence_span(row, document, source, &starts, PREPARED_POSITION_ENCODING)
                .is_some_and(|(span, _)| span == range)
    });
    let row = bindings
        .next()
        .ok_or("selected interface has no compiler binding")?;
    if bindings.next().is_some() {
        return Err("selected interface has ambiguous compiler bindings");
    }
    Ok((&row.symbol, range))
}

fn binding(
    document: &Document,
    definition: &Occurrence,
    source: &str,
    interface: &str,
    name: &str,
) -> Option<(Range<usize>, Range<usize>)> {
    let tree = csharp_tree(source)?;
    let starts = line_starts(source);
    let (definition_span, _) = occurrence_span(
        definition,
        document,
        source,
        &starts,
        PREPARED_POSITION_ENCODING,
    )?;
    let class_name = type_name(&definition.symbol)?;
    let class = declaration_nodes(&tree, "class_declaration")
        .into_iter()
        .find(|node| {
            node.child_by_field_name("name").is_some_and(|field| {
                field.byte_range() == definition_span
                    && source.get(field.byte_range()) == Some(&class_name)
            })
        })?;
    let base_list = class
        .named_children(&mut class.walk())
        .find(|node| node.kind() == "base_list")?;
    let mut cursor = base_list.walk();
    let mut sites = base_list
        .named_children(&mut cursor)
        .filter_map(|node| {
            let span = node.byte_range();
            // This scope supports a direct unqualified base exactly. In particular
            // a matching identifier nested inside a generic argument is not a base.
            (node.kind() == "identifier" && source.get(span.clone()) == Some(name)).then_some(span)
        })
        .filter(|span| {
            document
                .occurrences
                .iter()
                .filter(|row| {
                    row.symbol == interface
                        && row.symbol_roles & 1 == 0
                        && occurrence_span(
                            row,
                            document,
                            source,
                            &starts,
                            PREPARED_POSITION_ENCODING,
                        )
                        .is_some_and(|(bound, _)| &bound == span)
                })
                .count()
                == 1
        });
    let site = sites.next()?;
    sites.next().is_none().then_some((definition_span, site))
}

fn retrieve(root: &Path, symbol: &str, preparation: &str) -> Result<Value, &'static str> {
    let (path, name) = symbol
        .strip_suffix("#interface")
        .and_then(|id| id.split_once("::"))
        .ok_or("expected C# interface symbol")?;
    let selected = relative(path)
        .filter(|path| {
            path.extension()
                .is_some_and(|ext| ext.eq_ignore_ascii_case("cs"))
        })
        .ok_or("expected C# interface source path")?;
    let project = open_prepared_project(root, preparation)?;
    let documents = project.documents()?;
    let document = documents
        .get(selected)
        .ok_or("selected declaration is outside prepared project")?;
    let source = project
        .source(selected)
        .ok_or("selected source is not currently reopenable")?;
    let (interface, interface_span) = selected_interface(document, &source, name)?;
    let candidates: BTreeSet<_> = documents
        .values()
        .flat_map(|doc| &doc.symbols)
        .filter(|info| {
            info.relationships
                .iter()
                .any(|edge| edge.is_implementation && edge.symbol == interface)
        })
        .map(|info| info.symbol.as_str())
        .collect();
    let mut definitions: BTreeMap<_, Option<(&Path, &Document, &Occurrence)>> = BTreeMap::new();
    let mut interface_definition_count = 0;
    for (&path, &document) in &documents {
        for row in document
            .occurrences
            .iter()
            .filter(|row| row.symbol_roles & 1 != 0)
        {
            if row.symbol == interface {
                interface_definition_count += 1;
            }
            if candidates.contains(row.symbol.as_str()) {
                definitions
                    .entry(row.symbol.as_str())
                    .and_modify(|previous| *previous = None)
                    .or_insert(Some((path, document, row)));
            }
        }
    }
    if interface_definition_count != 1 {
        return Err("selected interface has ambiguous compiler definitions");
    }
    let mut rows = BTreeMap::new();
    for candidate in &candidates {
        let Some(Some((path, document, definition))) = definitions.get(candidate).copied() else {
            continue;
        };
        let Some(text) = project.source(path) else {
            continue;
        };
        let Some((definition_span, base_span)) =
            binding(document, definition, &text, interface, name)
        else {
            continue;
        };
        let key = (path, definition_span.start, definition_span.end);
        let class = local_import::endpoint_range(path, &text, definition_span)
            .ok_or("invalid implementation coordinates")?;
        let base = local_import::endpoint_range(path, &text, base_span)
            .ok_or("invalid base coordinates")?;
        rows.insert(key, json!({"implementation":class,"base":base}));
    }
    project.confirm_current()?;
    let omitted = rows.len() != candidates.len();
    let implementations: Vec<_> = rows.into_values().collect();
    let source = local_import::endpoint_range(selected, &source, interface_span)
        .ok_or("invalid interface coordinates")?;
    Ok(json!({
        "status":"resolved",
        "coverage":if omitted || !project.compilation_succeeded {"partial"} else {"prepared"},
        "preparation":{"project":project.project,"build_context":project.image},
        "source":source,
        "implementation_count":implementations.len(),
        "implementations":implementations,
        "implementations_omitted":omitted,
    }))
}

fn unavailable(reason: &str) -> Value {
    json!({"status":"unresolved","coverage":"unavailable","implementations":[],"implementation_count":0,"implementations_omitted":false,"reason":reason})
}

pub(crate) fn lookup(root: &Path, args: &Value, mcp: bool) -> Result<Value, String> {
    let object = args.as_object().ok_or("expected arguments object")?;
    if object
        .keys()
        .any(|k| !["repo", "symbol_id", "prepared", "max_result_bytes"].contains(&k.as_str()))
    {
        return Err("unknown implementation argument".into());
    }
    let repo = args["repo"]
        .as_str()
        .filter(|value| !value.is_empty() && value.len() <= 4096)
        .ok_or("expected repo")?;
    let repo = Path::new(repo);
    let active = root
        .canonicalize()
        .map_err(|_| "cannot identify active checkout")?;
    if !repo.is_absolute() || repo.canonicalize().ok().as_deref() != Some(active.as_path()) {
        return Err("repo must identify the active checkout by absolute path".into());
    }
    let budget = args
        .get("max_result_bytes")
        .map(|value| {
            value
                .as_u64()
                .and_then(|n| u32::try_from(n).ok())
                .filter(|&n| n >= crate::response::MIN_RESULT_BYTES)
                .ok_or("invalid max_result_bytes")
        })
        .transpose()?
        .unwrap_or(16384)
        .min(1024 * 1024) as usize;
    let symbol = args["symbol_id"].as_str().ok_or("expected symbol_id")?;
    let prep = args["prepared"]
        .as_str()
        .ok_or("expected preparation path")?;
    let value = retrieve(&active, symbol, prep).unwrap_or_else(unavailable);
    Ok(bound(value, budget, mcp))
}
fn bound(mut value: Value, budget: usize, mcp: bool) -> Value {
    let render = |value: &Value| {
        if mcp {
            json!({"content":[{"type":"text","text":value.to_string()}]})
        } else {
            value.clone()
        }
    };
    if render(&value).to_string().len() <= budget {
        return render(&value);
    }
    let rows = std::mem::take(
        value["implementations"]
            .as_array_mut()
            .expect("reference rows are an array"),
    );
    value["coverage"] = json!("partial");
    value["implementations_omitted"] = json!(true);
    value["budget_truncated"] = json!(true);
    value["implementation_count"] = json!(0);
    // When the selected declaration or metadata cannot fit, keep the explicit
    // partial result. Do not retain coordinates with a shortened excerpt.
    if render(&value).to_string().len() > budget {
        value = json!({"status":"resolved", "coverage":"partial", "implementations":[],
            "implementation_count":0, "implementations_omitted":true, "budget_truncated":true,
            "reason":"implementation evidence exceeds result budget; retry with a larger max_result_bytes"});
    }
    let mut prefix = Vec::new();
    let base = render(&value).to_string().len();
    let mut used = base;
    for row in rows {
        // Account for count digit growth as well as commas and escaped text.
        let count = prefix.len() + 1;
        let next = used
            + response::outline_row_bytes(&row, mcp)
            + usize::from(!prefix.is_empty())
            + count.to_string().len()
            - prefix.len().max(1).to_string().len();
        if next > budget {
            break;
        }
        prefix.push(row);
        used = next;
    }
    // A compact response without selection identity must not return rows.
    if value.get("source").is_some() {
        value["implementation_count"] = json!(prefix.len());
        value["implementations"] = Value::Array(prefix);
    }
    render(&value)
}

#[cfg(test)]
mod tests {
    use super::*;
    use scip::types::PositionEncoding;

    const INTERFACE: &str = "scip-dotnet nuget . . Service/IWork#";
    const CLASS: &str = "scip-dotnet nuget . . Service/Derived#";
    const UNRELATED: &str = "scip-dotnet nuget . . Other/IWork#";

    fn occurrence(source: &str, name: &str, symbol: &str, definition: bool) -> Occurrence {
        let start = source.find(name).unwrap();
        let column = source[..start].encode_utf16().count() as i32;
        Occurrence {
            symbol: symbol.into(),
            symbol_roles: i32::from(definition),
            range: vec![0, column, column + name.len() as i32],
            ..Default::default()
        }
    }

    #[test]
    fn exact_implementation_binding_uses_utf16_and_rejects_an_unrelated_symbol() {
        let source = "/* 🚀 */ public class Derived : IWork {}\r\n";
        let definition = occurrence(source, "Derived", CLASS, true);
        let mut document = Document {
            position_encoding: PositionEncoding::UTF16CodeUnitOffsetFromLineStart.into(),
            occurrences: vec![
                definition.clone(),
                occurrence(source, "IWork", INTERFACE, false),
            ],
            ..Default::default()
        };
        let (class, base) = binding(&document, &definition, source, INTERFACE, "IWork").unwrap();
        assert_eq!(&source[class.clone()], "Derived");
        assert_eq!(&source[base.clone()], "IWork");
        assert_eq!(class.start, source.find("Derived").unwrap());
        assert_eq!(base.start, source.find("IWork").unwrap());
        document.occurrences[1].symbol = UNRELATED.into();
        assert!(binding(&document, &definition, source, INTERFACE, "IWork").is_none());
    }

    #[test]
    fn exact_implementation_binding_rejects_transitive_only_or_nested_candidates() {
        for source in [
            "class Derived : Parent<IWork> {}",
            "class Derived : Parent {}",
        ] {
            let definition = occurrence(source, "Derived", CLASS, true);
            let mut document = Document {
                occurrences: vec![definition.clone()],
                ..Default::default()
            };
            if source.contains("IWork") {
                document
                    .occurrences
                    .push(occurrence(source, "IWork", INTERFACE, false));
            }
            assert!(binding(&document, &definition, source, INTERFACE, "IWork").is_none());
        }
    }

    #[test]
    fn exact_implementation_binding_reports_same_name_declaration_ambiguity() {
        let source =
            "namespace First { interface IWork {} } namespace Other { interface IWork {} }";
        let document = Document {
            occurrences: vec![occurrence(source, "IWork", INTERFACE, true)],
            ..Default::default()
        };
        assert_eq!(
            selected_interface(&document, source, "IWork"),
            Err("selected interface declaration is ambiguous")
        );
    }

    #[test]
    fn exact_implementation_budget_keeps_a_whole_prefix() {
        let row =
            |name: &str| json!({"implementation":{"excerpt":name},"base":{"excerpt":"IWork"}});
        let sample = json!({
            "status":"resolved","coverage":"prepared","source":{"excerpt":"IWork"},
            "implementation_count":2,"implementations_omitted":false,
            "implementations":[row("Derived"),row(&"a".repeat(500))],
        });
        for mcp in [false, true] {
            for limit in [320, 420] {
                let wire = bound(sample.clone(), limit, mcp);
                assert!(wire.to_string().len() <= limit);
                let value = if mcp {
                    serde_json::from_str(wire["content"][0]["text"].as_str().unwrap()).unwrap()
                } else {
                    wire
                };
                assert_eq!(value["coverage"], "partial");
                assert_eq!(value["implementations_omitted"], true);
                if limit == 420 {
                    assert_eq!(value["implementations"], json!([row("Derived")]));
                }
            }
        }
    }
}
