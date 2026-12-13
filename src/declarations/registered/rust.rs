//! Original rules derived from tree-sitter-rust 0.24.2's published node schema.
use super::super::engine::{Action, Rule, Scope};
use tree_sitter::Node;

pub(in crate::declarations) static RULES: &[Rule] = &[
    Rule {
        node: "function_item",
        action: Action::Named {
            field: "name",
            kind: "function",
            member_kind: "method",
        },
    },
    Rule {
        node: "struct_item",
        action: Action::FileNamed {
            field: "name",
            kind: "struct",
        },
    },
    Rule {
        node: "enum_item",
        action: Action::FileNamed {
            field: "name",
            kind: "enum",
        },
    },
    Rule {
        node: "impl_item",
        action: Action::Scope(inherent),
    },
];

fn inherent(node: Node<'_>) -> Option<Scope<'_>> {
    if node.child_by_field_name("trait").is_some() {
        return None;
    }
    let mut name = node.child_by_field_name("type")?;
    if name.kind() == "generic_type" {
        name = name.child_by_field_name("type")?;
    }
    // Qualified paths, references, tuples and other complex self types are
    // outside this syntactic subset. No semantic type or cfg resolution.
    if name.kind() != "type_identifier" {
        return None;
    }
    Some(Scope {
        name,
        body: node.child_by_field_name("body")?,
    })
}
