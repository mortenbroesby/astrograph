//! Opt-in source-derived calls; no retained state or inferred runtime effects.
use crate::{local_import, search};
use oxc_allocator::Allocator;
use oxc_ast::{
    AstKind,
    ast::{BindingPattern, Expression},
};
use serde_json::{Value, json};
use std::path::Path;

pub(crate) fn enabled() -> bool {
    std::env::var_os("ASTROGRAPH_CONTROL_SOURCE").is_some_and(|v| v == "1")
}

fn call(name: &str, arguments: Value) -> Value {
    json!({"name":name,"arguments":arguments})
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
        let AstKind::IdentifierReference(id) = node.kind() else {
            continue;
        };
        if !hit.bytes.contains(&(id.span.start as usize)) {
            continue;
        }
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
            AstKind::VariableDeclarator(d) => {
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
        let previous = actions
            .iter()
            .position(|a: &Value| a["call"]["arguments"] == args);
        if previous.is_some_and(|i| binding.is_none() || actions[i].get("local_binding").is_some())
        {
            continue;
        }
        // Reuse the resolver, including its semantic use-site, ambiguity,
        // configuration and current-byte checks. Navigation alone is not proof.
        if lookups == 6 {
            break;
        }
        lookups += 1;
        let Ok(resolved) = local_import::follow_at(root, &hit.path, name, Some(line)) else {
            continue;
        };
        if resolved["status"] != "resolved" {
            continue;
        }
        let mut action = json!({"reason":"Verified source binding; follow for import and declaration evidence",
            "source_use":local_import::endpoint(&hit.path,&source,id.span),
            "call":call("follow_import",args)});
        if let Some(binding) = binding {
            action["local_binding"] = binding;
        }
        if let Some(i) = previous {
            actions[i] = action;
        } else {
            actions.push(action);
        }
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
