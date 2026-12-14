use super::super::{engine::Symbol, projection::Candidate};
use super::Match;

pub(super) fn candidate(found: &Match<'_, '_>) -> Candidate {
    Candidate::shared(Symbol {
        name: found.name.byte_range(),
        span: found.node.byte_range(),
        parent: found.owner.map(|owner| owner.byte_range()),
        kind: if found.kind == "class" {
            "class"
        } else {
            "method"
        },
    })
}
