//! Compact evidence for a deliberately bounded synchronous object factory.
use oxc_ast::{
    AstKind,
    ast::{Expression, ObjectExpression, ObjectPropertyKind, Program, PropertyKind, Statement},
};
use oxc_semantic::Semantic;
use oxc_span::{GetSpan, Span};

pub(super) struct ReturnedObject {
    pub span: Span,
    pub member: Option<(String, Span)>,
}

/// Use the same parsed destination as the import resolver.
pub(super) fn find(
    program: &Program<'_>,
    destination: Span,
    member: Option<&str>,
) -> Option<ReturnedObject> {
    let analyzed = oxc_semantic::SemanticBuilder::new()
        .with_check_syntax_error(true)
        .build(program);
    if !analyzed.errors.is_empty() {
        return None;
    }
    let nodes = analyzed.semantic.nodes();
    let function = nodes.iter().find_map(|node| match node.kind() {
        AstKind::Function(f) if f.span == destination => Some(f),
        _ => None,
    })?;
    if function.r#async || function.generator {
        return None;
    }
    let symbol = function.id.as_ref()?.symbol_id.get()?;
    if analyzed
        .semantic
        .scoping()
        .get_resolved_references(symbol)
        .any(|r| r.is_write())
    {
        return None;
    }
    let body = function.body.as_ref()?;
    let Statement::ReturnStatement(returned) = body.statements.last()? else {
        return None;
    };
    if returned.span.size() as usize > crate::search::MAX_EXCERPT {
        return None;
    }
    let Some(Expression::ObjectExpression(object)) = &returned.argument else {
        return None;
    };
    // Fixed own keys only: no spreads, computed keys, getters or methods.
    if object.properties.iter().any(|property| {
        !matches!(property,
        ObjectPropertyKind::ObjectProperty(p) if !p.computed && !p.method && p.kind == PropertyKind::Init)
    }) {
        return None;
    }
    for node in nodes.iter() {
        if !matches!(node.kind(), AstKind::ReturnStatement(_)) {
            continue;
        }
        let owner = nodes.ancestor_kinds(node.id()).find(|kind| {
            matches!(
                kind,
                AstKind::Function(_) | AstKind::ArrowFunctionExpression(_)
            )
        });
        if matches!(owner, Some(AstKind::Function(f)) if f.span == function.span)
            && node.kind().span() != returned.span
        {
            return None;
        }
    }
    Some(ReturnedObject {
        span: returned.span,
        member: member.and_then(|name| member_target(&analyzed.semantic, object, name)),
    })
}

/// Resolve the value in the already verified return using its original lexical scope.
/// No name-based fallback: only an unwritten local function declaration qualifies.
fn member_target(
    semantic: &Semantic<'_>,
    object: &ObjectExpression<'_>,
    member: &str,
) -> Option<(String, Span)> {
    let mut properties = object
        .properties
        .iter()
        .filter_map(|property| match property {
            ObjectPropertyKind::ObjectProperty(p)
                if p.key.static_name().as_deref() == Some(member) =>
            {
                Some(p)
            }
            _ => None,
        });
    let property = properties.next()?;
    if properties.next().is_some() {
        return None;
    }
    let Expression::Identifier(id) = &property.value else {
        return None;
    };
    let scoping = semantic.scoping();
    let symbol = scoping.get_reference(id.reference_id.get()?).symbol_id()?;
    if !scoping.symbol_redeclarations(symbol).is_empty()
        || scoping
            .get_resolved_references(symbol)
            .any(|r| r.is_write())
    {
        return None;
    }
    let AstKind::Function(function) = semantic.nodes().kind(scoping.symbol_declaration(symbol))
    else {
        return None;
    };
    if !function.is_function_declaration() || function.body.is_none() {
        return None;
    }
    Some((function.id.as_ref()?.name.to_string(), function.span))
}
