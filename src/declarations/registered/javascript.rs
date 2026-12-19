use std::borrow::Cow;
use std::collections::HashMap;
use std::ops::Range;
use std::rc::Rc;

use tree_sitter::Node;

use super::super::{
    Dialect,
    engine::Symbol,
    projection::{Candidate, Presentation},
};
use super::{Match, Registration, validity::type_operator_rhs_after_newline};

fn module_declaration(node: Node<'_>) -> bool {
    let Some(parent) = node.parent() else {
        return false;
    };
    if parent.kind() == "program" {
        return true;
    }
    parent.kind() == "export_statement"
        && parent.child_by_field_name("declaration") == Some(node)
        && parent
            .parent()
            .is_some_and(|group| group.kind() == "program")
}

fn ambient(node: Node<'_>) -> Node<'_> {
    node.parent()
        .filter(|parent| parent.kind() == "ambient_declaration")
        .unwrap_or(node)
}

// Follow only wrappers that preserve the value. A descendant search would
// also find callbacks passed to factories and functions inside object literals.
fn callable_initializer(mut node: Node<'_>) -> bool {
    loop {
        let take_last = match node.kind() {
            "arrow_function" | "function_expression" | "generator_function" => return true,
            "parenthesized_expression"
            | "instantiation_expression"
            | "as_expression"
            | "satisfies_expression"
            | "non_null_expression" => false,
            "type_assertion" => true,
            _ => return false,
        };
        let mut cursor = node.walk();
        let mut children = node
            .named_children(&mut cursor)
            .filter(|child| !child.is_extra());
        let Some(inner) = (if take_last {
            children.last()
        } else {
            children.next()
        }) else {
            return false;
        };
        node = inner;
    }
}

fn using_statement<'tree>(node: Node<'tree>, source: &str) -> Option<Node<'tree>> {
    let parent = node.parent()?;
    let expression = if parent.kind() == "await_expression" {
        parent
    } else {
        node
    };
    let parent = expression.parent()?;
    let (first, statement) = if parent.kind() == "sequence_expression" {
        (
            parent
                .named_children(&mut parent.walk())
                .find(|child| !child.is_extra())?,
            parent.parent()?,
        )
    } else {
        (expression, parent)
    };
    if statement.kind() != "expression_statement" || !statement.parent().is_some_and(statement_list)
    {
        return None;
    }
    let assignment = if first.kind() == "await_expression" {
        first
            .named_children(&mut first.walk())
            .find(|child| !child.is_extra())?
    } else {
        first
    };
    let token = assignment.child(0)?;
    let binding = assignment.child_by_field_name("left")?;
    // A line terminator separates the contextual keyword from the next
    // expression. Comments containing a line terminator have the same effect.
    let gap = &source[token.end_byte()..binding.start_byte()];
    (token.kind() == "using" && !gap.contains(['\n', '\r', '\u{2028}', '\u{2029}']))
        .then_some(statement)
}

pub(super) fn statement_list(node: Node<'_>) -> bool {
    matches!(node.kind(), "program" | "statement_block")
}

pub(super) fn first_nontrivia(node: Node<'_>) -> Option<Node<'_>> {
    node.named_children(&mut node.walk())
        .find(|child| !child.is_extra())
}

fn using_prefix(mut expression: Node<'_>) -> Option<(Node<'_>, Option<Node<'_>>)> {
    if expression.kind() == "sequence_expression" {
        expression = first_nontrivia(expression)?;
    }
    let await_token = if expression.kind() == "await_expression" {
        let token = expression
            .child(0)
            .filter(|token| token.kind() == "await")?;
        expression = first_nontrivia(expression)?;
        Some(token)
    } else {
        None
    };
    if expression.kind() != "assignment_expression" {
        return None;
    }
    let token = expression
        .child(0)
        .filter(|token| token.kind() == "using")?;
    Some((token, await_token))
}

fn recovered_prefixes<'tree>(
    error: Node<'tree>,
    mut record: impl FnMut((Node<'tree>, Option<Node<'tree>>)),
) {
    let mut statement_start = true;
    for child in error
        .children(&mut error.walk())
        .filter(|child| child.is_error() || !child.is_extra())
    {
        if statement_start {
            let prefix = match child.kind() {
                "using" => Some((child, None)),
                "await" => next_significant_sibling(child)
                    .filter(|next| next.kind() == "using")
                    .map(|using| (using, Some(child))),
                _ => using_prefix(child),
            };
            if let Some(prefix) = prefix {
                record(prefix);
            }
        }
        // Recovery can swallow the next declaration in the same ERROR node.
        // Trust an explicit semicolon at this level, never infer an ASI boundary.
        statement_start = child.kind() == ";"
            || (child.is_error()
                && child
                    .children(&mut child.walk())
                    .filter(|token| !token.is_extra())
                    .last()
                    .is_some_and(|token| token.kind() == ";"));
    }
}

fn next_recovery_sibling(node: Node<'_>) -> Option<Node<'_>> {
    let mut node = node.next_sibling()?;
    while node.is_extra() && !node.is_error() {
        node = node.next_sibling()?;
    }
    Some(node)
}

fn initialized_using(tree: &tree_sitter::Tree, span: &Range<usize>) -> bool {
    let Some(token) = tree
        .root_node()
        .descendant_for_byte_range(span.start, span.end)
    else {
        return false;
    };
    let Some(declaration) = token.parent() else {
        return false;
    };
    declaration.kind() == "lexical_declaration"
        && declaration.start_byte() == span.start
        && declaration.parent().is_some_and(statement_list)
        && declaration
            .named_children(&mut declaration.walk())
            .filter(|child| !child.is_extra())
            .all(|child| {
                child.kind() == "variable_declarator"
                    && child
                        .child_by_field_name("name")
                        .is_some_and(|name| name.kind() == "identifier")
                    && child.child_by_field_name("value").is_some()
            })
}

fn recovered_identifier(node: Node<'_>) -> bool {
    let Some(next) = next_recovery_sibling(node) else {
        return false;
    };
    if next.is_error() {
        return next.child(0).is_some_and(|first| {
            first.kind() == ")" || (next.child_count() == 1 && matches!(first.kind(), ":" | "="))
        });
    }
    matches!(next.kind(), ":" | ")" | "=")
}

fn recovered_label(error: Node<'_>) -> Option<Range<usize>> {
    if !error.is_error() {
        return None;
    }
    let label = error
        .child(0)
        .filter(|child| child.kind() == "identifier")?;
    let colon = next_recovery_sibling(label)?;
    (colon.kind() == ":").then_some(label.byte_range())
}

fn adapted_label(
    tree: &tree_sitter::Tree,
    using: &Range<usize>,
    label: &Range<usize>,
    awaiting: bool,
) -> bool {
    let Some(identifier) = tree
        .root_node()
        .descendant_for_byte_range(using.start, using.end)
        .filter(|node| node.kind() == "identifier" && node.byte_range() == *using)
    else {
        return false;
    };
    let Some(mut statement) = identifier.parent() else {
        return false;
    };
    if awaiting {
        if statement.kind() != "await_expression" {
            return false;
        }
        let Some(parent) = statement.parent() else {
            return false;
        };
        statement = parent;
    }
    statement.kind() == "expression_statement"
        && statement.parent().is_some_and(statement_list)
        && next_recovery_sibling(statement)
            .filter(|node| node.kind() == "labeled_statement")
            .and_then(|node| node.child_by_field_name("label"))
            .is_some_and(|node| node.byte_range() == *label)
}

fn has_line_terminator(source: &str) -> bool {
    source.contains(['\n', '\r', '\u{2028}', '\u{2029}'])
}

fn adapted_identifier(tree: &tree_sitter::Tree, span: &Range<usize>) -> bool {
    tree.root_node()
        .descendant_for_byte_range(span.start, span.end)
        .is_some_and(|node| node.kind() == "identifier" && node.byte_range() == *span)
}

/// TypeScript's pinned grammar treats typed using declarations as recovered
/// assignments and treats some ordinary identifiers as keywords. Substitute
/// equal-width tokens in the proved statement and identifier positions. The
/// resulting tree's byte offsets still address the input source.
fn repair_typed_using(
    root: Node<'_>,
    source: &str,
    registration: &Registration,
) -> Option<tree_sitter::Tree> {
    let mut replacements = Vec::new();
    let mut identifiers = Vec::new();
    let mut labels = Vec::new();
    let mut record = |(using, await_token): (Node<'_>, Option<Node<'_>>)| {
        if source.get(using.byte_range()) != Some("using")
            || await_token.is_some_and(|token| source.get(token.byte_range()) != Some("await"))
        {
            return;
        }
        let Some(next) = next_recovery_sibling(using) else {
            return;
        };
        if has_line_terminator(&source[using.end_byte()..next.start_byte()]) {
            if let Some(label) = recovered_label(next) {
                labels.push((using.byte_range(), label, await_token.is_some()));
            }
        } else if await_token
            .is_none_or(|token| !has_line_terminator(&source[token.end_byte()..using.start_byte()]))
        {
            replacements.push((
                using.byte_range(),
                await_token.map(|token| token.byte_range()),
            ));
        }
    };
    let mut cursor = root.walk();
    'nodes: loop {
        let node = cursor.node();
        if node.has_error() && node.parent().is_some_and(statement_list) {
            match node.kind() {
                "expression_statement" => {
                    if let Some(prefix) = first_nontrivia(node).and_then(using_prefix) {
                        record(prefix);
                    }
                }
                "ERROR" => recovered_prefixes(node, &mut record),
                "labeled_statement" => {
                    // With contextual labels enabled a malformed typed resource
                    // sequence can be recovered as one label with an ERROR before
                    // its colon. Use only a leading await and an ERROR starting at
                    // the using token. The reparse verifies initialized bindings.
                    if let Some(await_token) = node
                        .child_by_field_name("label")
                        .filter(|label| source.get(label.byte_range()) == Some("await"))
                        && let Some(error) =
                            next_recovery_sibling(await_token).filter(|child| child.is_error())
                        && error.child(0).is_some_and(|first| first.kind() == "using")
                    {
                        recovered_prefixes(error, |(using, prefix)| {
                            let leading_await =
                                (using.start_byte() == error.start_byte()).then_some(await_token);
                            record((using, prefix.or(leading_await)));
                        });
                    }
                }
                _ => (),
            }
        }
        if node.is_error() {
            identifiers.extend(
                node.children(&mut node.walk())
                    .filter(|child| {
                        child.kind() == "using"
                            && source.get(child.byte_range()) == Some("using")
                            && (recovered_identifier(*child)
                                || (node.parent().is_some_and(statement_list)
                                    && node.child(0) == Some(*child)
                                    && next_recovery_sibling(*child).is_some_and(|next| {
                                        next.kind() == "identifier"
                                            && has_line_terminator(
                                                &source[child.end_byte()..next.start_byte()],
                                            )
                                    })))
                    })
                    .map(|child| child.byte_range()),
            );
        }
        if node.has_error() && cursor.goto_first_child() {
            continue;
        }
        while !cursor.goto_next_sibling() {
            if !cursor.goto_parent() {
                break 'nodes;
            }
        }
    }
    if replacements.is_empty() && identifiers.is_empty() && labels.is_empty() {
        return None;
    }
    let mut adapted = source.to_owned();
    for (using, await_token) in &replacements {
        adapted.replace_range(using.clone(), "const");
        if let Some(await_token) = await_token {
            adapted.replace_range(await_token.clone(), "     ");
        }
    }
    for identifier in &identifiers {
        adapted.replace_range(identifier.clone(), "us_ng");
    }
    for (using, _, _) in &labels {
        adapted.replace_range(using.clone(), "us_ng");
    }
    let tree = registration.parse_strict(&adapted)?;
    (replacements
        .iter()
        .all(|(using, _)| initialized_using(&tree, using))
        && identifiers
            .iter()
            .all(|span| adapted_identifier(&tree, span))
        && labels
            .iter()
            .all(|(using, label, awaiting)| adapted_label(&tree, using, label, *awaiting)))
    .then_some(tree)
}

/// A line-separated new expression can be recovered as a type operator
/// following a class. Treat only that misparsed keyword as an identifier before
/// reparsing, and preserve the original source for projections.
fn repair_split_class_operator(root: Node<'_>, source: &str) -> Option<String> {
    let mut repaired: Option<String> = None;
    let mut cursor = root.walk();
    loop {
        let node = cursor.node();
        if node.has_error()
            && let Some(keyword) = split_class_new_keyword(node, source)
        {
            repaired
                .get_or_insert_with(|| source.to_owned())
                .replace_range(
                    keyword.byte_range(),
                    &"x".repeat(keyword.byte_range().len()),
                );
        }
        if node.has_error() && cursor.goto_first_child() {
            continue;
        }
        while !cursor.goto_next_sibling() {
            if !cursor.goto_parent() {
                return repaired;
            }
        }
    }
}

fn split_class_new_keyword<'tree>(statement: Node<'tree>, source: &str) -> Option<Node<'tree>> {
    if !statement.parent().is_some_and(class_statement_parent) {
        return None;
    }
    let mut head = match statement.kind() {
        "expression_statement" => first_nontrivia(statement)?,
        "export_statement" if default_export(statement) => {
            statement.child_by_field_name("value")?
        }
        _ => return None,
    };
    while head.kind() != "class" {
        head = first_nontrivia(head).filter(|child| child.start_byte() == head.start_byte())?;
    }
    let container = match head.parent()?.kind() {
        "as_expression" | "satisfies_expression" => head.parent()?,
        "expression_statement" => next_recovery_sibling(head).filter(|node| node.is_error())?,
        _ => return None,
    };
    let keyword = container
        .children(&mut container.walk())
        .find(|token| matches!(token.kind(), "as" | "satisfies"))?;
    let mut following = next_recovery_sibling(keyword)?;
    while following.is_error() {
        following = following
            .children(&mut following.walk())
            .find(|child| child.is_error() || !child.is_extra())?;
    }
    (following.kind() == "new"
        && has_line_terminator(&source[keyword.end_byte()..following.start_byte()]))
    .then_some(keyword)
}

fn default_export(node: Node<'_>) -> bool {
    node.kind() == "export_statement"
        && node
            .children(&mut node.walk())
            .any(|child| child.kind() == "default")
}

pub(super) fn class_statement_parent(parent: Node<'_>) -> bool {
    statement_list(parent) || matches!(parent.kind(), "switch_case" | "switch_default")
}

fn simple_expression_type(node: Node<'_>) -> bool {
    match node.kind() {
        "type_identifier" => true,
        "parenthesized_type" | "tuple_type" => node
            .named_children(&mut node.walk())
            .filter(|child| !child.is_extra())
            .all(|child| child.kind() == "type_identifier"),
        _ => false,
    }
}

fn continued_declaration_statement<'tree>(
    declaration: Node<'tree>,
    source: &str,
) -> Option<Node<'tree>> {
    let expression = declaration.parent()?;
    if first_nontrivia(expression) != Some(declaration)
        || !simple_expression_type(type_operator_rhs_after_newline(expression, source)?)
    {
        return None;
    }
    let statement = expression.parent()?;
    match statement.kind() {
        "expression_statement"
            if statement.parent().is_some_and(|parent| {
                (declaration.kind() != "class" && parent.kind() != "labeled_statement")
                    || class_statement_parent(parent)
            }) =>
        {
            Some(statement)
        }
        "export_statement" if default_export(statement) => Some(statement),
        _ => None,
    }
}

fn method_owner<'tree>(node: Node<'tree>, source: &str) -> Option<Node<'tree>> {
    let body = node.parent()?;
    if body.kind() != "class_body" {
        return None;
    }
    let class = body.parent()?;
    if matches!(
        class.kind(),
        "class_declaration" | "abstract_class_declaration"
    ) && module_declaration(ambient(class))
        || class.kind() == "class"
            && continued_declaration_statement(class, source).is_some_and(module_declaration)
    {
        class.child_by_field_name("name")
    } else {
        None
    }
}

fn method_signature_end(node: Node<'_>) -> usize {
    next_significant_sibling(node)
        .filter(|next| next.kind() == ";")
        .map_or(node.end_byte(), |next| next.end_byte())
}

fn method_start(node: Node<'_>) -> usize {
    let mut start = node.start_byte();
    let mut sibling = node.prev_sibling();
    while let Some(previous) = sibling {
        if previous.kind() == "decorator" {
            start = previous.start_byte();
        } else if !previous.is_extra() {
            break;
        }
        sibling = previous.prev_sibling();
    }
    start
}

fn outline<'tree>(
    found: &Match<'tree, '_>,
    source: &str,
) -> Option<(&'static str, Option<Node<'tree>>, Range<usize>)> {
    let node = found.node;
    let (kind, owner, span) = match found.kind {
        "function" | "signature" if module_declaration(ambient(node)) => {
            ("function", None, ambient(node).byte_range())
        }
        "class" if module_declaration(ambient(node)) => ("class", None, ambient(node).byte_range()),
        "continued_class" | "continued_function"
            if continued_declaration_statement(node, source).is_some_and(module_declaration) =>
        {
            let kind = if found.kind == "continued_class" {
                "class"
            } else {
                "function"
            };
            (kind, None, node.byte_range())
        }
        "binding"
            if node
                .parent()
                .is_some_and(|parent| module_declaration(ambient(parent)))
                && node
                    .child_by_field_name("value")
                    .is_some_and(callable_initializer) =>
        {
            ("function", None, node.byte_range())
        }
        "using"
            if using_statement(node, source).is_some_and(module_declaration)
                && node
                    .child_by_field_name("right")
                    .is_some_and(callable_initializer) =>
        {
            ("function", None, found.name.start_byte()..node.end_byte())
        }
        "field"
            if node
                .child_by_field_name("value")
                .is_some_and(callable_initializer) =>
        {
            let owner = method_owner(node, source)?;
            ("method", Some(owner), method_start(node)..node.end_byte())
        }
        "method" | "method_signature" | "abstract_method" => {
            let owner = method_owner(node, source)?;
            let end = if found.kind == "method" {
                node.end_byte()
            } else {
                method_signature_end(node)
            };
            ("method", Some(owner), method_start(node)..end)
        }
        _ => return None,
    };
    Some((kind, owner, span))
}

fn exact(found: &Match<'_, '_>, source: &str) -> Option<Range<usize>> {
    let node = found.node;
    match found.kind {
        "function" | "signature" | "class" | "type" | "binding" => Some(node.byte_range()),
        "continued_class" | "continued_function"
            if continued_declaration_statement(node, source).is_some() =>
        {
            Some(node.byte_range())
        }
        "using" if using_statement(node, source).is_some() => {
            Some(found.name.start_byte()..node.end_byte())
        }
        "field" | "method" | "method_signature" if found.name.kind() != "string" => {
            let mut cursor = node.walk();
            let last_decorator = node.children_by_field_name("decorator", &mut cursor).last();
            let start = last_decorator
                .and_then(|decorator| next_significant_sibling(decorator))
                .map_or(node.start_byte(), |first| first.start_byte());
            let end = if found.kind == "method_signature" {
                node.child_by_field_name("return_type")
                    .or_else(|| node.child_by_field_name("parameters"))?
                    .end_byte()
            } else {
                node.end_byte()
            };
            Some(start..end)
        }
        _ => None,
    }
}

// Request-local: source ranges identify owners even when names repeat. Cache
// borrowed results too, so each owner's spelling is decoded only once.
#[derive(Default)]
pub(super) struct Owners(HashMap<Range<usize>, Option<Rc<str>>>);

impl Owners {
    fn decoded(&mut self, range: Range<usize>, source: &str) -> Option<Rc<str>> {
        self.0
            .entry(range.clone())
            .or_insert_with(|| match decode(&source[range], false) {
                Cow::Borrowed(_) => None,
                Cow::Owned(value) => Some(Rc::from(value)),
            })
            .clone()
    }
}

pub(super) fn candidate(
    found: &Match<'_, '_>,
    source: &str,
    owners: &mut Owners,
) -> Option<Candidate> {
    let outline = outline(found, source);
    // Only direct callable fields on named module classes are declarations.
    // Share that decision with exact lookup and discard data fields early.
    if found.kind == "field" && outline.is_none() {
        return None;
    }
    let owner = outline
        .as_ref()
        .and_then(|(_, owner, _)| *owner)
        .or_else(|| {
            let body = found.node.parent()?;
            (body.kind() == "class_body")
                .then(|| body.parent()?.child_by_field_name("name"))
                .flatten()
        });
    let kind = match found.kind {
        "class" | "continued_class" => "class",
        "function" | "continued_function" | "signature" => "function",
        "method" | "method_signature" | "abstract_method" | "field" => "method",
        "type" => match found.node.kind() {
            "interface_declaration" => "interface",
            "type_alias_declaration" => "type_alias",
            "enum_declaration" => "enum",
            _ => unreachable!("registered type capture node"),
        },
        "using" | "binding" => "binding",
        _ => unreachable!("registered JS capture kind"),
    };
    Some(Candidate {
        symbol: Symbol {
            name: found.name.byte_range(),
            span: found.node.byte_range(),
            parent: owner.map(|owner| owner.byte_range()),
            kind: outline.as_ref().map_or(kind, |(kind, _, _)| *kind),
        },
        exact: exact(found, source),
        // JS exact results historically omit owners, even for outlined methods.
        exact_owner: false,
        outline: outline.map(|(_, _, span)| {
            let raw = &source[found.name.byte_range()];
            let name = match found.name.kind() {
                "string" => decode(&raw[1..raw.len() - 1], true),
                "private_property_identifier" => Cow::Borrowed(raw),
                _ => decode(raw, false),
            };
            let owned = |name| match name {
                Cow::Owned(value) => Some(value),
                Cow::Borrowed(_) => None,
            };
            Presentation {
                span,
                // Quoted names also need presentation even when they have no escapes.
                name: if found.name.kind() == "string" {
                    Some(name.into_owned())
                } else {
                    owned(name)
                },
                parent: owner.and_then(|owner| owners.decoded(owner.byte_range(), source)),
            }
        }),
    })
}

fn next_significant_sibling(node: Node<'_>) -> Option<Node<'_>> {
    let mut node = node.next_sibling()?;
    while node.is_extra() {
        node = node.next_sibling()?;
    }
    Some(node)
}

// The parser separates escapes from literal text, but public outline names use
// their decoded value. Exact lookup continues to match the original byte span.
fn decode(raw: &str, string: bool) -> Cow<'_, str> {
    if !raw.contains('\\') {
        return Cow::Borrowed(raw);
    }
    let mut output = String::new();
    if decoded_code_points(raw, string, false, |value| {
        output.push(char::from_u32(value).unwrap_or(char::REPLACEMENT_CHARACTER));
    }) {
        Cow::Owned(output)
    } else {
        Cow::Borrowed(raw)
    }
}

pub(super) fn import_key(raw: &str, string: bool) -> Option<Vec<u16>> {
    let mut units = Vec::new();
    let mut valid = true;
    let decoded = decoded_code_points(raw, string, false, |value| {
        if let Ok(unit) = u16::try_from(value) {
            // ECMAScript strings retain lone UTF-16 surrogates.
            units.push(unit);
        } else if let Some(ch) = char::from_u32(value) {
            units.extend_from_slice(ch.encode_utf16(&mut [0; 2]));
        } else {
            valid = false;
        }
    });
    (decoded && valid).then_some(units)
}

pub(super) fn valid_identifier_name(raw: &str) -> bool {
    valid_identifier_segment(raw, true)
}

pub(super) fn valid_jsx_hyphenated_name(raw: &str) -> bool {
    let mut parts = raw.split('-');
    parts.next().is_some_and(valid_identifier_name)
        && parts.all(|part| valid_identifier_segment(part, part.starts_with('\\')))
}

fn valid_identifier_segment(raw: &str, require_start: bool) -> bool {
    if !raw.contains('\\') {
        let mut chars = raw.chars();
        return (!require_start || chars.next().is_some_and(identifier_start))
            && chars.all(identifier_continue);
    }

    let mut at_start = require_start;
    let mut valid = true;
    decoded_code_points(raw, false, true, |value| {
        valid &= char::from_u32(value).is_some_and(|c| {
            if at_start {
                identifier_start(c)
            } else {
                identifier_continue(c)
            }
        });
        at_start = false;
    }) && valid
        && !at_start
}

fn identifier_start(c: char) -> bool {
    matches!(c, '$' | '_') || unicode_id_start::is_id_start(c)
}

fn identifier_continue(c: char) -> bool {
    matches!(c, '$' | '_' | '\u{200c}' | '\u{200d}') || unicode_id_start::is_id_continue(c)
}

pub(super) fn module_export_name(raw: &str, string: bool) -> Option<Cow<'_, str>> {
    if !string && !valid_identifier_name(raw) {
        return None;
    }
    if !raw.contains('\\') {
        return Some(Cow::Borrowed(raw));
    }
    let mut name = String::new();
    let mut valid = true;
    let decoded = decoded_code_points(raw, string, true, |value| {
        if let Some(ch) = char::from_u32(value) {
            name.push(ch);
        } else {
            valid = false;
        }
    });
    (decoded && valid).then_some(Cow::Owned(name))
}

fn decoded_code_points(
    raw: &str,
    string: bool,
    require_fixed_surrogate_pair: bool,
    mut emit: impl FnMut(u32),
) -> bool {
    fn hex(input: &mut std::str::Chars<'_>, width: usize) -> Option<u32> {
        (0..width).try_fold(0, |value, _| Some(value * 16 + input.next()?.to_digit(16)?))
    }
    let mut input = raw.chars();
    while let Some(ch) = input.next() {
        if ch != '\\' {
            emit(u32::from(ch));
            continue;
        }
        let Some(escape) = input.next() else {
            return false;
        };
        let braced_unicode = escape == 'u' && input.as_str().starts_with('{');
        let value = match escape {
            'u' if braced_unicode => {
                let Some((digits, rest)) = input.as_str()[1..].split_once('}') else {
                    return false;
                };
                input = rest.chars();
                u32::from_str_radix(digits, 16).ok()
            }
            'u' => hex(&mut input, 4),
            'x' if string => hex(&mut input, 2),
            '\n' | '\u{2028}' | '\u{2029}' if string => continue,
            '\r' if string => {
                if input.as_str().starts_with('\n') {
                    input.next();
                }
                continue;
            }
            'n' if string => Some('\n' as u32),
            'r' if string => Some('\r' as u32),
            't' if string => Some('\t' as u32),
            'b' if string => Some(8),
            'f' if string => Some(12),
            'v' if string => Some(11),
            '0'..='7' if string => {
                let head = escape.to_digit(8).unwrap_or_default();
                let mut value = head;
                for _ in 0..if head < 4 { 2 } else { 1 } {
                    let Some(next) = input.clone().next().and_then(|next| next.to_digit(8)) else {
                        break;
                    };
                    input.next();
                    value = value * 8 + next;
                }
                Some(value)
            }
            other if string => Some(other as u32),
            _ => return false,
        };
        let Some(value) = value else {
            return false;
        };
        if (0xd800..=0xdbff).contains(&value)
            && input.as_str().starts_with("\\u")
            && (!require_fixed_surrogate_pair || (string && !braced_unicode))
        {
            let mut tail = input.as_str()[2..].chars();
            if let Some(low @ 0xdc00..=0xdfff) = hex(&mut tail, 4) {
                let combined = 0x10000 + ((value - 0xd800) << 10) + low - 0xdc00;
                emit(combined);
                input = tail;
                continue;
            }
        }
        emit(value);
    }
    true
}

fn has_word_joiner_between_tokens(root: Node<'_>, source: &str) -> bool {
    // The grammars skip U+2060 as trivia. Accept it only inside a single
    // token, such as a string, comment, or regular expression.
    source.match_indices('\u{2060}').any(|(start, joiner)| {
        root.descendant_for_byte_range(start, start + joiner.len())
            .is_none_or(|token| token.child_count() != 0)
    })
}

pub(super) fn parse_checked(
    registration: &Registration,
    source: &str,
    syntax: Dialect,
    comments: Option<&mut Vec<Range<usize>>>,
) -> Option<tree_sitter::Tree> {
    // Treat U+0085 as whitespace for JavaScript-family files. Replace its two
    // UTF-8 bytes with two ASCII spaces for parsing and project original bytes.
    let normalized = source
        .contains('\u{85}')
        .then(|| source.replace('\u{85}', "  "));
    let parser_source = normalized.as_deref().unwrap_or(source);
    let mut tree = registration.parse(parser_source)?;
    if tree.root_node().has_error() {
        if !syntax.is_typescript() {
            return None;
        }
        // Both repairs preserve byte offsets. Apply them in order so a file
        // containing both constructs keeps the class repair on the last parse.
        let repaired = repair_split_class_operator(tree.root_node(), parser_source);
        if let Some(adapted) = &repaired {
            tree = registration.parse(adapted)?;
        }
        if tree.root_node().has_error() {
            let adapted = repaired.as_deref().unwrap_or(parser_source);
            tree = repair_typed_using(tree.root_node(), adapted, registration)?;
        }
    }
    let root = tree.root_node();
    if !super::validity::valid(root, source, syntax, comments)
        || has_word_joiner_between_tokens(root, source)
    {
        return None;
    }
    Some(tree)
}
