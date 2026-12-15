//! Request-local syntax facts. These can rule out work but never prove a binding.
use super::{analysis, reexports::Hops};
use std::path::Path;
use tree_sitter::Node;

#[derive(Clone, Copy)]
pub(super) enum Demand<'a> {
    Callers { selected: bool },
    // Preserve unresolved call sites for outgoing queries and graph construction.
    Calls,
    Destination,
    References(&'a Path, &'a str, &'a Hops),
    Imports,
}

#[derive(Default)]
pub(super) struct Facts {
    pub(super) calls: bool,
    pub(super) imports: bool,
    pub(super) exports: bool,
    pub(super) forwarding: bool,
}

impl Facts {
    // Both passes call this while walking already charged named nodes.
    pub(super) fn observe(&mut self, node: Node<'_>, source: &str) -> bool {
        if analysis::dynamic_scope(node, source) {
            return false;
        }
        match node.kind() {
            "call_expression" => self.calls = true,
            "import_statement" => self.imports = true,
            "export_specifier" => self.exports = true,
            "export_statement" if node.child_by_field_name("source").is_some() => {
                self.forwarding = true
            }
            _ => {}
        }
        true
    }

    pub(super) fn needs_bindings(&self, demand: Demand<'_>, path: &Path) -> bool {
        match demand {
            Demand::Callers { selected } => selected || self.calls,
            // A callback or alias initializer can be the only use in a module.
            Demand::References(selected, _, _) => path == selected || self.imports,
            Demand::Imports => self.calls,
            Demand::Calls | Demand::Destination => true,
        }
    }
}
