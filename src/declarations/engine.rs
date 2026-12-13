//! Request-local, rule-driven traversal. Only explicitly opened scopes are visited.
use std::ops::Range;
use tree_sitter::{Language, Node};

use super::Declaration;

pub(super) struct Symbol {
    pub name: Range<usize>,
    pub span: Range<usize>,
    pub parent: Option<Range<usize>>,
    pub kind: &'static str,
}

impl Symbol {
    pub fn checked(self, source: &str) -> Option<Self> {
        let valid = |range: &Range<usize>| !range.is_empty() && source.get(range.clone()).is_some();
        (valid(&self.name)
            && valid(&self.span)
            && self.span.start <= self.name.start
            && self.name.end <= self.span.end
            && self.parent.as_ref().is_none_or(valid))
        .then_some(self)
    }

    pub fn declaration(self, lines: &[usize]) -> Declaration {
        Declaration {
            first_line: lines.partition_point(|&offset| offset <= self.span.start),
            name: self.name,
            span: self.span,
            parent: self.parent,
        }
    }
}

pub(super) struct Container<'tree> {
    pub name: Node<'tree>,
    pub body: Node<'tree>,
    pub kind: &'static str,
}

pub(super) struct Scope<'tree> {
    pub name: Node<'tree>,
    pub body: Node<'tree>,
}

pub(super) enum Action {
    Named {
        field: &'static str,
        kind: &'static str,
        member_kind: &'static str,
    },
    FileNamed {
        field: &'static str,
        kind: &'static str,
    },
    Container(for<'tree> fn(Node<'tree>) -> Option<Container<'tree>>),
    Scope(for<'tree> fn(Node<'tree>) -> Option<Scope<'tree>>),
}

pub(super) struct Rule {
    pub node: &'static str,
    pub action: Action,
}

pub(super) struct Rules {
    by_kind: Vec<Option<usize>>,
    rules: &'static [Rule],
    fields: Vec<Option<std::num::NonZeroU16>>,
}

impl Rules {
    pub fn compile(language: &Language, rules: &'static [Rule]) -> Option<Self> {
        let mut by_kind = vec![None; language.node_kind_count()];
        let mut fields = Vec::with_capacity(rules.len());
        for (index, rule) in rules.iter().enumerate() {
            let id = language.id_for_node_kind(rule.node, true);
            if language.node_kind_for_id(id) != Some(rule.node) {
                return None;
            }
            fields.push(match rule.action {
                Action::Named { field, .. } | Action::FileNamed { field, .. } => {
                    Some(language.field_id_for_name(field)?)
                }
                Action::Container(_) | Action::Scope(_) => None,
            });
            if by_kind[usize::from(id)].replace(index).is_some() {
                return None;
            }
        }
        Some(Self {
            by_kind,
            rules,
            fields,
        })
    }

    pub fn walk(&self, root: Node<'_>, source: &str) -> Option<Vec<Symbol>> {
        // Explicit scope frames keep local declarations out without recursively
        // walking function bodies. Exhaustion is incomplete evidence, never absence.
        let mut cursor = root.walk();
        if !cursor.goto_first_child() {
            return Some(Vec::new());
        }
        let mut scopes = vec![(cursor, None::<Range<usize>>)];
        let mut symbols = Vec::new();
        let mut remaining = 100_000usize;
        while let Some((cursor, owner)) = scopes.last() {
            remaining = remaining.checked_sub(1)?;
            let node = cursor.node();
            let mut child_scope = None;
            if let Some(index) = self
                .by_kind
                .get(usize::from(node.kind_id()))
                .copied()
                .flatten()
            {
                let rule = &self.rules[index];
                let candidate = match rule.action {
                    Action::Named {
                        kind, member_kind, ..
                    } => node
                        .child_by_field_id(self.fields[index]?.get())
                        .map(|name| Symbol {
                            name: name.byte_range(),
                            span: node.byte_range(),
                            parent: owner.clone(),
                            kind: if owner.is_some() { member_kind } else { kind },
                        }),
                    Action::Container(resolve) if owner.is_none() => {
                        resolve(node).map(|container| {
                            child_scope = Some((container.body, container.name.byte_range()));
                            Symbol {
                                name: container.name.byte_range(),
                                span: node.byte_range(),
                                parent: None,
                                kind: container.kind,
                            }
                        })
                    }
                    Action::FileNamed { kind, .. } if owner.is_none() => node
                        .child_by_field_id(self.fields[index]?.get())
                        .map(|name| Symbol {
                            name: name.byte_range(),
                            span: node.byte_range(),
                            parent: None,
                            kind,
                        }),
                    Action::Scope(resolve) if owner.is_none() => {
                        if let Some(scope) = resolve(node) {
                            let name = scope.name.byte_range();
                            if name.is_empty() || source.get(name.clone()).is_none() {
                                return None;
                            }
                            child_scope = Some((scope.body, name));
                        }
                        None
                    }
                    Action::Container(_) | Action::Scope(_) | Action::FileNamed { .. } => None,
                };
                if let Some(candidate) = candidate {
                    symbols.push(candidate.checked(source)?);
                }
            }
            // Advance the parent before entering a container, then restore it on exit.
            if !scopes.last_mut()?.0.goto_next_sibling() {
                scopes.pop();
            }
            if let Some((body, owner)) = child_scope {
                if scopes.len() >= 128 {
                    return None;
                }
                let mut cursor = body.walk();
                if cursor.goto_first_child() {
                    scopes.push((cursor, Some(owner)));
                }
            }
        }
        symbols.sort_by_key(|symbol| symbol.span.start);
        Some(symbols)
    }
}
