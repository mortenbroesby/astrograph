use tree_sitter::Node;

use super::super::{engine::Symbol, projection::Candidate};
use super::Match;

pub(super) fn candidate(found: &Match<'_, '_>) -> Option<Candidate> {
    let (kind, owner) = projection(found)?;
    Some(Candidate::shared(Symbol {
        name: found.name.byte_range(),
        span: found.node.byte_range(),
        parent: owner.map(|owner| owner.byte_range()),
        kind,
    }))
}

fn projection<'tree>(found: &Match<'tree, '_>) -> Option<(&'static str, Option<Node<'tree>>)> {
    fn parent(node: Node<'_>) -> Option<Node<'_>> {
        let parent = node.parent()?;
        if parent.kind() == "decorated_definition" {
            parent.parent()
        } else {
            Some(parent)
        }
    }
    let container = parent(found.node)?;
    match (found.kind, container.kind()) {
        ("class", "module") => Some(("class", None)),
        ("function", "module") => Some(("function", None)),
        ("method", "block") => {
            let class = container.parent()?;
            if class.kind() != "class_definition" || parent(class)?.kind() != "module" {
                return None;
            }
            Some(("method", Some(found.owner?)))
        }
        _ => None,
    }
}
