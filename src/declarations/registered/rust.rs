//! Match the checked tree directly. Lint suppression comments must never
//! affect declaration coverage, so use node matchers, not a lint scan.
use super::super::engine::Symbol;
use ast_grep_config::{GlobalRules, RuleConfig, from_yaml_string};
use ast_grep_core::{AstGrep, Node, matcher::MatcherExt, tree_sitter::StrDoc};
use ast_grep_language::SupportLang;
use std::ops::Range;
use tree_sitter::Tree;

type Rule = RuleConfig<SupportLang>;
type RustNode<'a> = Node<'a, StrDoc<SupportLang>>;

pub(super) struct Rules {
    item: Rule,
    local_type: Rule,
}

enum Scope {
    File,
    Members(Range<usize>),
    Body(Range<usize>),
}

fn name(rule: &Rule, node: &RustNode<'_>) -> Option<Range<usize>> {
    let hit = rule.matcher.match_node(node.clone())?;
    Some(hit.get_env().get_match("NAME")?.range())
}

impl Rules {
    pub(super) fn compile() -> Option<Self> {
        let rules =
            from_yaml_string::<SupportLang>(include_str!("rust.yml"), &GlobalRules::default())
                .ok()?;
        let [item, local_type]: [Rule; 2] = rules.try_into().ok()?;
        (item.id == "named-item" && local_type.id == "local-type")
            .then_some(Self { item, local_type })
    }

    fn implementation(&self, node: &RustNode<'_>) -> Option<Range<usize>> {
        let ty = node.field("type")?;
        let base = name(&self.local_type, &ty)?;
        if let Some(trait_node) = node.field("trait") {
            name(&self.local_type, &trait_node)?;
            // Preserve a contiguous original header, including type arguments.
            Some(trait_node.range().start..ty.range().end)
        } else {
            Some(base)
        }
    }

    pub(super) fn walk(&self, tree: Tree, source: &str) -> Option<Vec<Symbol>> {
        let doc = AstGrep::doc(StrDoc {
            src: source.to_owned(),
            lang: SupportLang::Rust,
            tree,
        });
        let root = doc.root();
        let mut symbols = Vec::new();
        let mut remaining = 100_000;
        self.visit(root, Scope::File, 0, &mut remaining, &mut symbols)?;
        Some(symbols)
    }

    fn visit(
        &self,
        body: RustNode<'_>,
        scope: Scope,
        depth: usize,
        remaining: &mut usize,
        symbols: &mut Vec<Symbol>,
    ) -> Option<()> {
        if depth >= 128 {
            return None;
        }
        for node in body.children() {
            *remaining = remaining.checked_sub(1)?;
            let child = match (&scope, node.kind().as_ref()) {
                (Scope::File, "impl_item") => self.implementation(&node).map(Scope::Members),
                (Scope::File, "trait_item") => Some(Scope::Members(name(&self.item, &node)?)),
                (scope, kind) => {
                    let (label, parent) = match (scope, kind) {
                        (Scope::File, "struct_item") => ("struct", None),
                        (Scope::File, "enum_item") => ("enum", None),
                        (Scope::File, "function_item") => ("function", None),
                        (Scope::Members(owner), "function_item" | "function_signature_item") => {
                            ("method", Some(owner.clone()))
                        }
                        (Scope::Body(owner), "function_item") => ("function", Some(owner.clone())),
                        _ => continue,
                    };
                    let name = name(&self.item, &node)?;
                    symbols.push(Symbol {
                        name: name.clone(),
                        span: node.range(),
                        parent,
                        kind: label,
                    });
                    (kind == "function_item").then_some(Scope::Body(name))
                }
            };
            if let Some(child) = child {
                self.visit(node.field("body")?, child, depth + 1, remaining, symbols)?;
            }
        }
        Some(())
    }
}
