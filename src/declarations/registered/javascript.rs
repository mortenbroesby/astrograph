use std::borrow::Cow;
use std::ops::Range;

use tree_sitter::Node;

use super::{EmitOutline, Match};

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

fn callable(mut node: Node<'_>) -> bool {
    loop {
        let take_last = match node.kind() {
            "arrow_function" | "function_expression" | "generator_function" => return true,
            "parenthesized_expression"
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

fn method_owner(node: Node<'_>) -> Option<Node<'_>> {
    let body = node.parent()?;
    if body.kind() != "class_body" {
        return None;
    }
    let class = body.parent()?;
    if matches!(
        class.kind(),
        "class_declaration" | "abstract_class_declaration"
    ) && module_declaration(ambient(class))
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

pub(super) fn outline(found: &Match<'_, '_>, source: &str, emit: &mut EmitOutline<'_>) {
    let node = found.node;
    let (kind, owner, span) = match found.kind {
        "function" | "signature" if module_declaration(ambient(node)) => {
            ("function", None, ambient(node).byte_range())
        }
        "class" if module_declaration(ambient(node)) => ("class", None, ambient(node).byte_range()),
        "binding"
            if node
                .parent()
                .is_some_and(|parent| module_declaration(ambient(parent)))
                && node.child_by_field_name("value").is_some_and(callable) =>
        {
            ("function", None, node.byte_range())
        }
        "method" | "method_signature" | "abstract_method" => {
            let Some(owner) = method_owner(node) else {
                return;
            };
            let end = if found.kind == "method" {
                node.end_byte()
            } else {
                method_signature_end(node)
            };
            ("method", Some(owner), method_start(node)..end)
        }
        _ => return,
    };
    let raw = &source[found.name.byte_range()];
    let name = match found.name.kind() {
        "string" => decode(&raw[1..raw.len() - 1], true),
        "private_property_identifier" => Cow::Borrowed(raw),
        _ => decode(raw, false),
    };
    let owner = owner.map(|name| decode(&source[name.byte_range()], false));
    emit(&name, kind, owner.as_deref(), span);
}

pub(super) fn exact(found: &Match<'_, '_>) -> Option<Range<usize>> {
    let node = found.node;
    match found.kind {
        "function" | "signature" | "class" | "type" | "binding" => Some(node.byte_range()),
        "method" | "method_signature" if found.name.kind() != "string" => {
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
    fn hex(input: &mut std::str::Chars<'_>, width: usize) -> Option<u32> {
        (0..width).try_fold(0, |value, _| Some(value * 16 + input.next()?.to_digit(16)?))
    }
    let mut output = String::new();
    let mut input = raw.chars();
    while let Some(ch) = input.next() {
        if ch != '\\' {
            output.push(ch);
            continue;
        }
        let Some(escape) = input.next() else {
            return Cow::Borrowed(raw);
        };
        let value = match escape {
            'u' if input.as_str().starts_with('{') => {
                let Some((digits, rest)) = input.as_str()[1..].split_once('}') else {
                    return Cow::Borrowed(raw);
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
            _ => return Cow::Borrowed(raw),
        };
        let Some(value) = value else {
            return Cow::Borrowed(raw);
        };
        if (0xd800..=0xdbff).contains(&value) && input.as_str().starts_with("\\u") {
            let mut tail = input.as_str()[2..].chars();
            if let Some(low @ 0xdc00..=0xdfff) = hex(&mut tail, 4) {
                let combined = 0x10000 + ((value - 0xd800) << 10) + low - 0xdc00;
                output.push(char::from_u32(combined).unwrap_or(char::REPLACEMENT_CHARACTER));
                input = tail;
                continue;
            }
        }
        output.push(char::from_u32(value).unwrap_or(char::REPLACEMENT_CHARACTER));
    }
    Cow::Owned(output)
}
