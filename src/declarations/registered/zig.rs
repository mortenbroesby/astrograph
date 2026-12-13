//! Original rules derived from tree-sitter-zig 1.1.2's published node schema.
use super::super::engine::{Action, Container, Rule};
use tree_sitter::Node;

pub(in crate::declarations) static RULES: &[Rule] = &[
    Rule {
        node: "function_declaration",
        action: Action::Named {
            field: "name",
            kind: "function",
            member_kind: "method",
        },
    },
    Rule {
        node: "variable_declaration",
        action: Action::Container(container),
    },
];

fn container(node: Node<'_>) -> Option<Container<'_>> {
    let mut cursor = node.walk();
    let mut children = node.children(&mut cursor);
    // These are tokens, not text matches: comments or strings containing const
    // must not promote a mutable binding to a declaration container.
    children
        .find(|child| matches!(child.kind(), "const" | "var"))
        .filter(|child| child.kind() == "const")?;
    let name = children.find(|child| child.kind() == "identifier")?;
    children.find(|child| child.kind() == "=")?;
    let mut body = children.find(|child| child.is_named() && !child.is_extra())?;
    // Only the grammar's transparent expression wrappers are accepted. Calls,
    // parentheses, nullable types and conditionals are not direct initializers.
    while matches!(body.kind(), "expression" | "type_expression") {
        let mut cursor = body.walk();
        let mut children = body
            .named_children(&mut cursor)
            .filter(|child| !child.is_extra());
        let child = children.next()?;
        if children.next().is_some() {
            return None;
        }
        body = child;
    }
    let kind = match body.kind() {
        "struct_declaration" => "struct",
        "enum_declaration" => "enum",
        "union_declaration" => "union",
        _ => return None,
    };
    Some(Container { name, body, kind })
}
