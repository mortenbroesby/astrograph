//! Compact evidence for a deliberately bounded synchronous object factory.
use super::use_site::{binding_at, binding_is_unwritten, function_scope, nodes};
use crate::source_range::ByteSpan;
use std::borrow::Cow;
use tree_sitter::Node;

pub(super) struct ReturnedObject {
    pub span: ByteSpan,
    pub member: Option<(String, ByteSpan)>,
}

fn span(node: Node<'_>) -> Option<ByteSpan> {
    Some(ByteSpan::new(
        node.start_byte().try_into().ok()?,
        node.end_byte().try_into().ok()?,
    ))
}

/// Use the same parsed destination as the import resolver.
pub(super) fn find(
    root: Node<'_>,
    function: Node<'_>,
    source: &str,
    member: Option<&str>,
    required_properties: &[&str],
) -> Option<ReturnedObject> {
    if function.kind() != "function_declaration"
        || function
            .children(&mut function.walk())
            .any(|child| child.kind() == "async")
    {
        return None;
    }
    let name = source.get(function.child_by_field_name("name")?.byte_range())?;
    if !binding_is_unwritten(root, function, source, name) {
        return None;
    }
    let body = function.child_by_field_name("body")?;
    let returned = body
        .named_children(&mut body.walk())
        .filter(|child| !child.is_extra())
        .last()?;
    if returned.kind() != "return_statement"
        || returned.byte_range().len() > crate::search::MAX_EXCERPT
    {
        return None;
    }
    let object = returned
        .named_children(&mut returned.walk())
        .find(|child| !child.is_extra())?;
    if object.kind() != "object"
        || properties(object).any(|child| property(child, source).is_none())
        || required_properties
            .iter()
            .any(|name| unique_property(object, source, name).is_none())
    {
        return None;
    }
    if nodes(body).any(|node| {
        node.kind() == "return_statement"
            && node != returned
            && std::iter::successors(node.parent(), Node::parent)
                .find(|parent| function_scope(*parent))
                == Some(function)
    }) {
        return None;
    }
    Some(ReturnedObject {
        span: span(returned)?,
        member: member.and_then(|name| member_target(root, object, source, name)),
    })
}

fn properties(object: Node<'_>) -> impl Iterator<Item = Node<'_>> {
    (0..object.named_child_count())
        .filter_map(move |index| object.named_child(index as u32))
        .filter(|child| !child.is_extra())
}

fn property<'tree, 'src>(
    node: Node<'tree>,
    source: &'src str,
) -> Option<(Cow<'src, str>, Node<'tree>)> {
    if node.kind() == "shorthand_property_identifier" {
        let name = source.get(node.byte_range())?;
        return Some((identifier_key(name)?, node));
    }
    if node.kind() != "pair" {
        return None;
    }
    let key = node.child_by_field_name("key")?;
    let raw = source.get(key.byte_range())?;
    let key = match key.kind() {
        "property_identifier" => identifier_key(raw)?,
        "string" => crate::declarations::module_specifier(raw)?,
        "number" => Cow::Borrowed(raw), // a direct call's property name cannot be a numeric literal
        _ => return None,
    };
    // A literal __proto__ setter changes the prototype rather than defining an own key.
    if key == "__proto__" {
        return None;
    }
    Some((key, node.child_by_field_name("value")?))
}

fn identifier_key(raw: &str) -> Option<Cow<'_, str>> {
    if raw.contains('\\') {
        let quoted = format!("\"{raw}\"");
        crate::declarations::module_specifier(&quoted).map(|key| Cow::Owned(key.into_owned()))
    } else {
        Some(Cow::Borrowed(raw))
    }
}

fn unique_property<'tree>(object: Node<'tree>, source: &str, name: &str) -> Option<Node<'tree>> {
    let mut members = properties(object).filter_map(|child| {
        let (key, value) = property(child, source)?;
        (key.as_ref() == name).then_some(value)
    });
    let value = members.next()?;
    members.next().is_none().then_some(value)
}

/// Resolve the value in the already verified return using its original lexical scope.
fn member_target(
    root: Node<'_>,
    object: Node<'_>,
    source: &str,
    member: &str,
) -> Option<(String, ByteSpan)> {
    let value = unique_property(object, source, member)?;
    if !matches!(value.kind(), "identifier" | "shorthand_property_identifier") {
        return None;
    }
    let name = source.get(value.byte_range())?;
    let declaration = binding_at(root, value, source, name)?;
    if declaration.kind() != "function_declaration"
        || !binding_is_unwritten(root, declaration, source, name)
    {
        return None;
    }
    Some((name.to_owned(), span(declaration)?))
}
