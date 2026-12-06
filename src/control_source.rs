//! Source-derived handler evidence with no retained state or inferred runtime effects.
use crate::{local_import, search};
use oxc_allocator::Allocator;
use oxc_ast::{
    AstKind,
    ast::{
        BindingPattern, Expression, IdentifierReference, JSXAttribute, JSXAttributeValue,
        JSXExpression, ObjectPropertyKind,
    },
};
use oxc_span::GetSpan;
use serde_json::{Value, json};
use std::{ops::Range, path::Path};

pub(crate) fn enabled() -> bool {
    std::env::var_os("ASTROGRAPH_CONTROL_SOURCE").is_some_and(|v| v == "1")
}

fn call(name: &str, arguments: Value) -> Value {
    json!({"name":name,"arguments":arguments})
}

// Named imports can appear inside a state-update callback. Hook receiver
// evidence belongs only to calls in the selected handler itself.
fn handler_target<'a>(
    handler: &'a JSXExpression<'a>,
    semantic: &oxc_semantic::Semantic<'a>,
) -> Option<&'a IdentifierReference<'a>> {
    let nodes = semantic.nodes();
    let scoping = semantic.scoping();
    let symbol_of =
        |id: &IdentifierReference| scoping.get_reference(id.reference_id.get()?).symbol_id();
    let imported = |id: &IdentifierReference| {
        symbol_of(id).is_some_and(|symbol| {
            matches!(
                nodes.kind(scoping.symbol_declaration(symbol)),
                AstKind::ImportSpecifier(_)
            )
        })
    };
    match handler {
        JSXExpression::Identifier(id) => return imported(id).then_some(id),
        JSXExpression::ArrowFunctionExpression(_) => {}
        _ => return None,
    }

    let span = handler.span();
    let mut receivers = Vec::new();
    let mut imports = Vec::new();
    for node in nodes.iter() {
        let AstKind::CallExpression(call) = node.kind() else {
            continue;
        };
        if !span.contains_inclusive(call.span) {
            continue;
        }
        let mut nested_functions = nodes
            .ancestors(node.id())
            .take_while(|parent| parent.kind().span() != span)
            .filter(|parent| {
                matches!(
                    parent.kind(),
                    AstKind::ArrowFunctionExpression(_) | AstKind::Function(_)
                )
            });
        if let Expression::Identifier(id) = &call.callee {
            // A named import inside a supplied state-updater callback is a
            // verified source use. An unused local function is not a handler.
            if imported(id)
                && nested_functions.all(|function| {
                    matches!(nodes.parent_kind(function.id()), AstKind::CallExpression(parent)
                    if parent.arguments.iter().any(|arg| arg.span() == function.kind().span()))
                })
            {
                imports.push(id.as_ref());
            }
            continue;
        }
        // A callback's own member calls do not identify the enclosing handler's receiver.
        if call.callee.get_member_expr().is_none() || nested_functions.next().is_some() {
            continue;
        }
        let mut object = &call.callee;
        while let Expression::StaticMemberExpression(member) = object {
            object = &member.object;
        }
        // Computed methods, 'this', and calls producing another receiver
        // cannot establish one source binding for this handler.
        let Expression::Identifier(id) = object else {
            return None;
        };
        receivers.push(id.as_ref());
    }
    let candidates = if receivers.is_empty() {
        imports
    } else {
        receivers
    };
    let first = *candidates.first()?;
    let symbol = symbol_of(first)?;
    candidates
        .iter()
        .all(|id| symbol_of(id) == Some(symbol))
        .then_some(first)
}

fn is_handler_source(path: &Path) -> bool {
    path.extension().and_then(|extension| extension.to_str()) == Some("tsx")
        && path.to_str().is_some_and(crate::mcp::valid_source_argument)
}

fn expression<'a>(attribute: &'a JSXAttribute<'a>) -> Option<&'a JSXExpression<'a>> {
    let Some(JSXAttributeValue::ExpressionContainer(container)) = &attribute.value else {
        return None;
    };
    (container.expression.span().size() as usize <= search::MAX_EXCERPT)
        .then_some(&container.expression)
}

fn verified_action(
    root: &Path,
    path: &Path,
    source: &str,
    attribute: &JSXAttribute<'_>,
    semantic: &oxc_semantic::Semantic<'_>,
    require_properties: bool,
) -> Option<Value> {
    let handler = expression(attribute)?;
    let id = handler_target(handler, semantic)?;
    let scoping = semantic.scoping();
    let symbol = scoping.get_reference(id.reference_id.get()?).symbol_id()?;
    let declaration = semantic.nodes().kind(scoping.symbol_declaration(symbol));
    let mut binding = None;
    let target = match declaration {
        AstKind::ImportSpecifier(_) => id,
        AstKind::VariableDeclarator(d) if d.kind.is_const() => {
            // Require an immutable simple local binding initialized by a direct call.
            let BindingPattern::BindingIdentifier(_) = &d.id else {
                return None;
            };
            if scoping
                .get_resolved_references(symbol)
                .any(|r| r.is_write())
            {
                return None;
            }
            let Some(Expression::CallExpression(c)) = &d.init else {
                return None;
            };
            let Expression::Identifier(callee) = &c.callee else {
                return None;
            };
            binding = Some(local_import::endpoint(path, source, d.span));
            callee
        }
        _ => return None,
    };
    let line = 1 + source[..target.span.start as usize]
        .bytes()
        .filter(|&b| b == b'\n')
        .count();
    let name = target.span.source_text(source);
    if !crate::mcp::valid_source_argument(name) {
        return None;
    }
    let args = json!({"path":path,"name":name,"use_line":line});
    let member = require_properties
        .then(|| directly_called_member(handler, id, semantic))
        .flatten();
    let resolved =
        local_import::resolve_member(root, path, name, Some(line), binding.is_some(), member)
            .ok()?;
    if resolved["status"] != "resolved"
        || resolved["use_site"] != local_import::endpoint(path, source, target.span())
    {
        return None;
    }
    let mut action = json!({"reason":"Verified source binding; follow for import and declaration evidence",
        "matched_attribute":local_import::endpoint(path, source, attribute.name.span()),
        "handler":local_import::endpoint(path, source, handler.span()),
        "source_use":local_import::endpoint(path, source, id.span),
        "call":call("follow_import",args)});
    if let Some(binding) = binding {
        action["local_binding"] = binding;
        if let Some(evidence) = resolved.get("returned_object") {
            if require_properties
                && !returned_properties_cover_handler(handler, id, semantic, evidence)
            {
                return None;
            }
            action["returned_object"] = evidence.clone();
        }
    }
    Some(action)
}

// A target describes one directly called static property of this exact receiver.
// Calls in nested callbacks and deeper member chains do not qualify.
fn directly_called_member<'a>(
    handler: &JSXExpression<'a>,
    receiver: &IdentifierReference<'a>,
    semantic: &oxc_semantic::Semantic<'a>,
) -> Option<&'a str> {
    let scoping = semantic.scoping();
    let symbol = scoping
        .get_reference(receiver.reference_id.get()?)
        .symbol_id()?;
    let mut selected = None;
    for node in semantic.nodes().iter() {
        let AstKind::CallExpression(call) = node.kind() else {
            continue;
        };
        if call.optional || !handler.span().contains_inclusive(call.span) {
            continue;
        }
        let Expression::StaticMemberExpression(member) = &call.callee else {
            continue;
        };
        if member.optional {
            continue;
        }
        let Expression::Identifier(id) = &member.object else {
            continue;
        };
        if scoping.get_reference(id.reference_id.get()?).symbol_id() != Some(symbol) {
            continue;
        }
        let owner = semantic.nodes().ancestor_kinds(node.id()).find(|kind| {
            matches!(
                kind,
                AstKind::Function(_) | AstKind::ArrowFunctionExpression(_)
            )
        })?;
        if owner.span() != handler.span() {
            continue;
        }
        let name = member.property.name.as_str();
        if selected.is_some_and(|previous| previous != name) {
            return None;
        }
        selected = Some(name);
    }
    selected
}

// The resolver has already verified the active return and bounded its excerpt.
// Interpret just that object with the same parser, rather than guessing keys
// from text or rereading and reinterpreting the destination file.
fn returned_properties_cover_handler(
    handler: &JSXExpression<'_>,
    receiver: &IdentifierReference<'_>,
    semantic: &oxc_semantic::Semantic<'_>,
    evidence: &Value,
) -> bool {
    let Some(text) = evidence["return"]["excerpt"].as_str() else {
        return false;
    };
    let Some(expression) = text.strip_prefix("return") else {
        return false;
    };
    let arena = Allocator::default();
    let Ok(Expression::ObjectExpression(object)) = oxc_parser::Parser::new(
        &arena,
        expression.trim().trim_end_matches(';'),
        oxc_span::SourceType::ts(),
    )
    .parse_expression() else {
        return false;
    };
    let scoping = semantic.scoping();
    let symbol_of =
        |id: &IdentifierReference| scoping.get_reference(id.reference_id.get()?).symbol_id();
    let symbol = symbol_of(receiver);
    let mut found = false;
    for node in semantic.nodes().iter() {
        let (object_expression, span) = match node.kind() {
            AstKind::StaticMemberExpression(member) => (&member.object, member.span),
            AstKind::ComputedMemberExpression(member) => (&member.object, member.span),
            _ => continue,
        };
        let Expression::Identifier(id) = object_expression.get_inner_expression() else {
            continue;
        };
        if symbol_of(id) != symbol {
            continue;
        }
        // A const binding does not freeze its members. A direct mutation can
        // change what the handler calls even if the import and return resolve.
        if semantic.nodes().ancestor_kinds(node.id()).any(|parent| {
            let target = match parent {
                AstKind::AssignmentExpression(expr) => expr.left.span(),
                AstKind::UpdateExpression(expr) => expr.argument.span(),
                AstKind::UnaryExpression(expr) if expr.operator.is_delete() => expr.argument.span(),
                AstKind::ForInStatement(stmt) => stmt.left.span(),
                AstKind::ForOfStatement(stmt) => stmt.left.span(),
                _ => return false,
            };
            target.contains_inclusive(span)
        }) {
            return false;
        }
        let AstKind::StaticMemberExpression(member) = node.kind() else {
            continue;
        };
        if !handler.span().contains_inclusive(span) {
            continue;
        }
        found = true;
        if object
            .properties
            .iter()
            .filter(|property| {
                matches!(property, ObjectPropertyKind::ObjectProperty(p)
                if p.key.static_name().as_deref() == Some(member.property.name.as_str()))
            })
            .count()
            != 1
        {
            return false;
        }
    }
    found
}

const MAX_HANDLER_CANDIDATES: usize = 6;

enum HandlerSelection<'a> {
    Occurrences(&'a [Range<usize>]),
    Range(Range<usize>),
}

fn selected_actions(
    root: &Path,
    path: &Path,
    source: &str,
    selection: HandlerSelection<'_>,
) -> Vec<Value> {
    let arena = Allocator::default();
    let Some(program) = local_import::parse(&arena, path, source) else {
        return Vec::new();
    };
    let analyzed = oxc_semantic::SemanticBuilder::new()
        .with_check_syntax_error(true)
        .build(&program);
    if !analyzed.errors.is_empty() {
        return Vec::new();
    }
    let semantic = analyzed.semantic;
    let attributes = semantic
        .nodes()
        .iter()
        .filter_map(|node| match node.kind() {
            AstKind::JSXAttribute(attribute)
                if attribute.name.span().source_text(source) == "onClick" =>
            {
                Some(attribute)
            }
            _ => None,
        });
    let require_properties = matches!(&selection, HandlerSelection::Range(_));
    let verify =
        |attribute| verified_action(root, path, source, attribute, &semantic, require_properties);
    let actions: Vec<_> = match selection {
        HandlerSelection::Occurrences(matched) => attributes
            .filter(|attribute| {
                let name = attribute.name.span();
                matched.contains(&(name.start as usize..name.end as usize))
                    && expression(attribute).is_some()
            })
            .take(MAX_HANDLER_CANDIDATES)
            .filter_map(verify)
            .collect(),
        HandlerSelection::Range(range) => attributes
            .filter(|attribute| {
                let span = attribute.span();
                range.start <= span.start as usize && span.end as usize <= range.end
            })
            .take(MAX_HANDLER_CANDIDATES)
            .filter_map(verify)
            .collect(),
    };
    if !actions.is_empty() && search::read_source(root, path).as_deref() != Some(source) {
        return Vec::new();
    }
    actions
}

// Existing search actions are attached to their originating result row.
pub(crate) fn actions(root: &Path, hit: &search::Hit, occurrences: bool) -> Vec<Value> {
    if !is_handler_source(&hit.path) {
        return Vec::new();
    }
    let Some(source) = search::read_source(root, &hit.path) else {
        return Vec::new();
    };
    if source.get(hit.bytes.clone()) != Some(hit.text.as_str()) {
        return Vec::new();
    }
    if !occurrences {
        return vec![
            json!({"reason":"Find UI click handlers in this source file", "call":call("search_code",
            json!({"query":"onClick","mode":"occurrences","path":hit.path,"limit":10}))}),
        ];
    }
    selected_actions(
        root,
        &hit.path,
        &source,
        HandlerSelection::Occurrences(&hit.matched),
    )
}

pub(crate) fn range_connections(
    root: &Path,
    path: &Path,
    source: &str,
    range: Range<usize>,
) -> Vec<Value> {
    if !is_handler_source(path)
        || !source
            .get(range.clone())
            .is_some_and(|excerpt| excerpt.contains("onClick"))
    {
        return Vec::new();
    }
    selected_actions(root, path, source, HandlerSelection::Range(range))
        .into_iter()
        .filter_map(range_connection)
        .collect()
}

fn range_connection(mut action: Value) -> Option<Value> {
    let returned = action.get_mut("returned_object")?.take();
    let mut handler = action.get_mut("handler")?.take();
    let mut binding = action.get_mut("local_binding")?.take();
    // Handler text and the two local endpoint paths are already in the range response.
    let fields = handler.as_object_mut()?;
    fields.remove("path");
    fields.remove("excerpt");
    binding.as_object_mut()?.remove("path");
    let mut connection = json!({
        "handler": handler,
        "local_binding": binding,
        "import": returned.get("import")?,
        "return": returned.get("return")?,
    });
    if let Some(target) = returned.get("member_target") {
        connection["member_target"] = target.clone();
    }
    Some(connection)
}

pub(crate) fn retry(args: &Value) -> Value {
    let mut args = args.clone();
    args.as_object_mut()
        .expect("MCP arguments are an object")
        .remove("include");
    json!({"reason":"No matches within the strict include glob; retry without that filter", "call":call("search_code",args)})
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn range_connection_rejects_stale_snapshot() -> std::io::Result<()> {
        let root = std::env::temp_dir().join(format!(
            "astrograph-stale-handler-range-{}",
            std::process::id()
        ));
        std::fs::create_dir(&root)?;
        let root = root.canonicalize()?;
        std::fs::create_dir(root.join(".git"))?;
        let path = Path::new("panel.tsx");
        let source = "import { controls } from './active';\n\
                      function Panel() { const ui = controls();\n\
                      return <button onClick={() => ui.act()}/>; }\n";
        std::fs::write(
            root.join("active.ts"),
            "export function controls() { return { act }; }",
        )?;
        std::fs::write(root.join(path), source)?;
        assert_eq!(
            range_connections(&root, path, source, 0..source.len()).len(),
            1
        );
        // A same-length current edit must invalidate even an otherwise valid
        // snapshot with unchanged handler and binding coordinates.
        let edited = source.replace("function Panel", "function Other");
        std::fs::write(root.join(path), &edited)?;
        assert!(range_connections(&root, path, source, 0..source.len()).is_empty());
        assert_eq!(
            range_connections(&root, path, &edited, 0..edited.len()).len(),
            1
        );
        std::fs::remove_dir_all(root)?;
        Ok(())
    }
}
