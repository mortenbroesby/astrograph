//! Declaration tokens belonging to a contiguous top-level TypeScript overload.
//! Callers still check the body against every other binding in its scope.
use std::collections::HashSet;
use tree_sitter::Node;

pub(crate) fn declaration(statement: Node<'_>) -> Option<Node<'_>> {
    if statement.kind() == "export_statement" {
        statement.child_by_field_name("declaration")
    } else {
        Some(statement)
    }
}

// A default export is not a named export, even when its function has a name.
fn part(statement: Node<'_>) -> Option<(Node<'_>, Node<'_>)> {
    let function = declaration(statement)?;
    if !matches!(
        function.kind(),
        "function_signature" | "function_declaration"
    ) || statement.has_error()
        || (statement.kind() == "export_statement"
            && statement
                .children(&mut statement.walk())
                .any(|child| child.kind() == "default"))
    {
        return None;
    }
    Some((function, function.child_by_field_name("name")?))
}

/// Return name offsets so exact lookup can use the checked tree after projection.
/// Only commit a run when the next declaration supplies its implementation.
pub(crate) fn signatures(root: Node<'_>, source: &str) -> HashSet<usize> {
    let mut matched = HashSet::new();
    let mut pending = Vec::new();
    let mut previous = None;
    for statement in root.named_children(&mut root.walk()) {
        let Some((function, name)) = part(statement) else {
            pending.clear();
            continue;
        };
        let key = (
            &source[name.byte_range()],
            statement.kind() == "export_statement",
        );
        if previous != Some(key) {
            pending.clear();
        }
        previous = Some(key);
        if function.kind() == "function_signature" {
            pending.push(name.start_byte());
        } else if function.child_by_field_name("body").is_some() {
            matched.extend(pending.drain(..));
        } else {
            pending.clear();
        }
    }
    matched
}
