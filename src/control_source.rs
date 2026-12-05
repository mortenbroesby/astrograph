//! Opt-in source-derived calls; no retained state or inferred runtime effects.
use crate::{local_import, search};
use oxc_allocator::Allocator;
use oxc_ast::{
    AstKind,
    ast::{BindingPattern, Expression, IdentifierReference, JSXAttributeValue, JSXExpression},
};
use oxc_span::GetSpan;
use serde_json::{Value, json};
use std::path::Path;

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

// Search rows remain unchanged. Actions are limited to six and are discarded
// with their originating row by the response budgeter.
pub(crate) fn actions(root: &Path, hit: &search::Hit, occurrences: bool) -> Vec<Value> {
    if hit.path.extension().and_then(|v| v.to_str()) != Some("tsx") {
        return Vec::new();
    }
    if !hit
        .path
        .to_str()
        .is_some_and(crate::mcp::valid_source_argument)
    {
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
    let arena = Allocator::default();
    let Some(program) = local_import::parse(&arena, &hit.path, &source) else {
        return Vec::new();
    };
    let analyzed = oxc_semantic::SemanticBuilder::new()
        .with_check_syntax_error(true)
        .build(&program);
    if !analyzed.errors.is_empty() {
        return Vec::new();
    }
    let semantic = analyzed.semantic;
    let nodes = semantic.nodes();
    let scoping = semantic.scoping();
    let mut actions = Vec::new();
    let mut lookups = 0;
    for node in nodes.iter() {
        let AstKind::JSXAttribute(attribute) = node.kind() else {
            continue;
        };
        let name_span = attribute.name.span();
        if name_span.source_text(&source) != "onClick"
            || !hit
                .matched
                .contains(&(name_span.start as usize..name_span.end as usize))
        {
            continue;
        }
        let Some(JSXAttributeValue::ExpressionContainer(container)) = &attribute.value else {
            continue;
        };
        let handler = &container.expression;
        if handler.span().size() as usize > search::MAX_EXCERPT {
            continue;
        }
        if lookups == 6 {
            break;
        }
        lookups += 1;
        let Some(id) = handler_target(handler, &semantic) else {
            continue;
        };
        let Some(reference) = id.reference_id.get() else {
            continue;
        };
        let Some(symbol) = scoping.get_reference(reference).symbol_id() else {
            continue;
        };
        let declaration = nodes.get_node(scoping.symbol_declaration(symbol));
        let mut binding = None;
        let target = match declaration.kind() {
            AstKind::ImportSpecifier(_) => id,
            AstKind::VariableDeclarator(d) if d.kind.is_const() => {
                // Only an immutable simple local binding initialized by a direct
                // call. Parameters, destructuring, assignments and properties
                // do not establish this connection.
                let BindingPattern::BindingIdentifier(_) = &d.id else {
                    continue;
                };
                if scoping
                    .get_resolved_references(symbol)
                    .any(|r| r.is_write())
                {
                    continue;
                }
                let Some(Expression::CallExpression(c)) = &d.init else {
                    continue;
                };
                let Expression::Identifier(callee) = &c.callee else {
                    continue;
                };
                binding = Some(local_import::endpoint(&hit.path, &source, d.span));
                callee
            }
            _ => continue,
        };
        let line = 1 + source[..target.span.start as usize]
            .bytes()
            .filter(|&b| b == b'\n')
            .count();
        let name = target.span.source_text(&source);
        if !crate::mcp::valid_source_argument(name) {
            continue;
        }
        let args = json!({"path":hit.path,"name":name,"use_line":line});
        // Reuse the resolver, including its semantic use-site, ambiguity,
        // configuration and current-byte checks. Navigation alone is not proof.
        let Ok(resolved) =
            local_import::resolve(root, &hit.path, name, Some(line), binding.is_some())
        else {
            continue;
        };
        if resolved["status"] != "resolved"
            || resolved["use_site"] != local_import::endpoint(&hit.path, &source, target.span())
        {
            continue;
        }
        let mut action = json!({"reason":"Verified source binding; follow for import and declaration evidence",
            "matched_attribute":local_import::endpoint(&hit.path,&source,name_span),
            "handler":local_import::endpoint(&hit.path,&source,handler.span()),
            "source_use":local_import::endpoint(&hit.path,&source,id.span),
            "call":call("follow_import",args)});
        if let Some(binding) = binding {
            action["local_binding"] = binding;
            if let Some(evidence) = resolved.get("returned_object") {
                action["returned_object"] = evidence.clone();
            }
        }
        actions.push(action);
        if actions.len() == 6 {
            break;
        }
    }
    if search::read_source(root, &hit.path).as_deref() != Some(&source) {
        return Vec::new();
    }
    actions
}

pub(crate) fn retry(args: &Value) -> Value {
    let mut args = args.clone();
    args.as_object_mut()
        .expect("MCP arguments are an object")
        .remove("include");
    json!({"reason":"No matches within the strict include glob; retry without that filter", "call":call("search_code",args)})
}
