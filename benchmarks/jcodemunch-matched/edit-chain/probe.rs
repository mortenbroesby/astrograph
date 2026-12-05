// Single-file JS pilot. Emit only direct calls between named top-level functions.
use oxc_ast::AstKind;
use oxc_span::{GetSpan, SourceType};
use serde_json::json;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let path = std::env::args_os().nth(1).ok_or("expected JS file path")?;
    let source = std::fs::read_to_string(path)?;
    let arena = oxc_allocator::Allocator::default();
    let parsed = oxc_parser::Parser::new(&arena, &source, SourceType::cjs()).parse();
    if !parsed.errors.is_empty() {
        return Err("invalid JS fixture".into());
    }
    let analysis = oxc_semantic::SemanticBuilder::new().build(&parsed.program);
    if !analysis.errors.is_empty() {
        return Err("invalid JS bindings".into());
    }
    let semantic = analysis.semantic;
    let nodes = semantic.nodes();
    let scopes = semantic.scoping();
    let line = |offset: u32| {
        1 + source.as_bytes()[..offset as usize]
            .iter()
            .filter(|&&b| b == b'\n')
            .count()
    };
    let mut edges = Vec::new();
    for node in nodes.iter() {
        let AstKind::IdentifierReference(reference) = node.kind() else {
            continue;
        };
        let call_id = nodes.parent_id(node.id());
        let AstKind::CallExpression(call) = nodes.kind(call_id) else {
            continue;
        };
        if call.callee.span() != reference.span {
            continue;
        }
        let Some(symbol) = reference
            .reference_id
            .get()
            .and_then(|id| scopes.get_reference(id).symbol_id())
        else {
            continue;
        };
        let target_id = scopes.symbol_declaration(symbol);
        let AstKind::Function(target) = nodes.kind(target_id) else {
            continue;
        };
        if !matches!(nodes.parent_kind(target_id), AstKind::Program(_)) {
            continue;
        }
        let Some(target) = &target.id else { continue };
        let statement_id = nodes.parent_id(call_id);
        let role = match nodes.kind(statement_id) {
            AstKind::ReturnStatement(_) => "return",
            AstKind::ExpressionStatement(_) => "statement",
            _ => continue,
        };
        let body = nodes.parent_id(statement_id);
        if !matches!(nodes.kind(body), AstKind::FunctionBody(_)) {
            continue;
        }
        let caller_id = nodes.parent_id(body);
        let AstKind::Function(caller) = nodes.kind(caller_id) else {
            continue;
        };
        if !matches!(nodes.parent_kind(caller_id), AstKind::Program(_)) {
            continue;
        }
        let Some(caller) = &caller.id else { continue };
        edges.push(json!({
            "caller": caller.name.as_str(), "caller_line": line(caller.span.start),
            "caller_bytes": [caller.span.start, caller.span.end], "role": role,
            "call_bytes": [reference.span.start, reference.span.end], "call_line": line(reference.span.start),
            "target": target.name.as_str(), "target_line": line(target.span.start),
            "target_bytes": [target.span.start, target.span.end]
        }));
    }
    println!("{}", serde_json::to_string(&edges)?);
    Ok(())
}
