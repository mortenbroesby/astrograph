//! Request-local evidence for one explicit TypeScript forwarding statement.
use super::*;
use crate::local_import::use_site::nodes;

// Two spellings can denote the same public name. Reject collisions on
// both sides of a named forwarding clause, including destructured bindings.
pub(super) fn conflicts<'a>(
    root: tree_sitter::Node<'_>,
    source: &'a str,
) -> HashSet<std::borrow::Cow<'a, str>> {
    use crate::local_import::use_site::{identifier_name, pattern_leaves};
    let mut seen = HashSet::new();
    let mut signatures = None;
    let mut ambiguous = HashSet::new();
    let mut record = |node: tree_sitter::Node<'_>| {
        let raw = &source[node.byte_range()];
        let public = if node.kind() == "string" {
            crate::declarations::module_specifier(raw)
        } else {
            identifier_name(raw)
        };
        if let Some(name) = public
            && !seen.insert(name.clone())
        {
            ambiguous.insert(name);
        }
    };
    for stmt in root.named_children(&mut root.walk()) {
        if stmt.kind() != "export_statement"
            || analysis::token(stmt, "default")
            || analysis::token(stmt, "type")
        {
            continue;
        }
        if let Some(decl) = stmt.child_by_field_name("declaration") {
            if let Some(name) = decl.child_by_field_name("name") {
                if decl.kind() == "function_signature"
                    && signatures
                        .get_or_insert_with(|| {
                            crate::declarations::overloads::signatures(root, source)
                        })
                        .contains(&name.start_byte())
                {
                    continue;
                }
                record(name);
            } else {
                for child in decl.named_children(&mut decl.walk()) {
                    if let Some(name) = child.child_by_field_name("name") {
                        pattern_leaves(name).for_each(&mut record);
                    }
                }
            }
        } else if let Some(namespace) = stmt
            .named_children(&mut stmt.walk())
            .find(|child| child.kind() == "namespace_export")
        {
            if let Some(name) = namespace
                .named_children(&mut namespace.walk())
                .find(|child| matches!(child.kind(), "identifier" | "string"))
            {
                record(name);
            }
        } else {
            for item in nodes(stmt).filter(|n| n.kind() == "export_specifier") {
                if !analysis::token(item, "type")
                    && let Some(alias) = item
                        .child_by_field_name("alias")
                        .or_else(|| item.child_by_field_name("name"))
                {
                    record(alias);
                }
            }
        }
    }
    ambiguous
}

pub(super) fn collect_import_spans(
    dialect: crate::declarations::Dialect,
    source: &str,
) -> Option<std::sync::Arc<[exclusions::ImportStatement]>> {
    let tree = crate::declarations::parse_javascript(source, dialect)?;
    checked_import_spans(tree.root_node())
}

pub(super) fn checked_import_spans(
    root: tree_sitter::Node<'_>,
) -> Option<std::sync::Arc<[exclusions::ImportStatement]>> {
    let mut statements = Vec::new();
    for statement in root.named_children(&mut root.walk()) {
        if statement.kind() != "import_statement" || analysis::token(statement, "type") {
            continue;
        }
        let Some(token) = statement.child_by_field_name("source") else {
            continue;
        };
        let span = |node: tree_sitter::Node<'_>| {
            Some(Span::new(
                node.start_byte().try_into().ok()?,
                node.end_byte().try_into().ok()?,
            ))
        };
        let source_span = span(token)?;
        let mut names = Vec::new();
        let mut visits = 0;
        for node in nodes(statement) {
            visits += 1;
            if node.kind() == "import_specifier"
                && !analysis::token(node, "type")
                && let Some(token) = node.child_by_field_name("name")
            {
                names.push((visits, span(token)?));
            }
        }
        statements.push(exclusions::ImportStatement {
            source: source_span,
            visits,
            names: names.into_boxed_slice(),
        });
    }
    Some(statements.into())
}

pub(super) struct Hop {
    pub module: Rc<Path>,
    pub span: Span,
    pub path: Rc<Path>,
    pub name: String,
}

#[derive(Default)]
pub(super) struct Hops(BTreeMap<PathBuf, BTreeMap<String, Hop>>);

impl Hops {
    pub(super) fn is_empty(&self) -> bool {
        self.0.is_empty()
    }

    pub fn get(&self, module: &Path, name: &str) -> Option<&Hop> {
        self.0.get(module)?.get(name)
    }

    // A name match only admits an import for normal resolution. The resolved
    // path must still identify this exact module before the binding can move.
    pub fn candidate(&self, importer: &Path, specifier: &str, name: &str) -> bool {
        if self.0.is_empty() {
            return false;
        }
        let Some(base) = local_import::target_path(importer, specifier) else {
            return false;
        };
        import_candidates(base, &["ts", "tsx"]).any(|path| self.get(&path, name).is_some())
    }

    pub fn references(
        root: &Path,
        sources: &BTreeMap<PathBuf, String>,
        selected: &Path,
        name: &str,
        budget: &mut ScanBudget,
        mut session: Option<&mut exclusions::Session>,
    ) -> (Self, Option<&'static str>) {
        use crate::declarations::Dialect;
        use crate::local_import::use_site::identifier_name;

        let decoded = identifier_name(name);
        let selected_name = decoded.as_deref().unwrap_or(name);
        let possible: HashSet<_> = sources
            .iter()
            .filter(|(p, s)| {
                p.as_path() != selected
                    && s.contains("export")
                    && s.contains("from")
                    && s.contains(selected_name)
            })
            .map(|(p, _)| p.as_path())
            .collect();
        if possible.is_empty() {
            return (Self::default(), None);
        }
        let mut demand: BTreeMap<&Path, HashSet<_>> = BTreeMap::new();
        // Keep only borrowed module keys and source names. A long specifier
        // shared by many imports must never be copied once per binding.
        for (importer, source) in sources {
            if !source.contains("import") {
                continue;
            }
            let Some(dialect) = Dialect::from_path(importer) else {
                continue;
            };
            let records = match session.as_deref_mut() {
                Some(cache) => cache.import_spans(dialect, source),
                None => collect_import_spans(dialect, source),
            };
            let Some(records) = records else { continue };
            for statement in records.iter() {
                let Some(base) =
                    crate::declarations::module_specifier(statement.source.source_text(source))
                        .and_then(|spec| local_import::target_path(importer, &spec))
                else {
                    continue;
                };
                for candidate in import_candidates(base, &["ts", "tsx"]) {
                    let module = candidate.as_path();
                    if module != selected && !possible.contains(module) {
                        continue;
                    };
                    if module == importer {
                        continue;
                    }
                    // Replay node visits in source order so an exhausted scan consumes
                    // its last visit and preserves earlier configuration lookups.
                    let mut names = statement.names.iter().peekable();
                    for position in 1..=statement.visits {
                        if let Err(reason) = budget.visit(1) {
                            return (Self::default(), Some(reason));
                        }
                        if let Some((_, token)) = names.next_if(|(at, _)| *at == position)
                            && let Some(imported) = identifier_name(token.source_text(source))
                        {
                            if module == selected {
                                if imported == selected_name {
                                    let _ = budget.config_allows(root, importer);
                                }
                            } else if let Some(&key) = possible.get(module) {
                                demand.entry(key).or_default().insert(imported);
                            }
                        }
                    }
                }
            }
        }
        Self::build(
            root,
            sources.iter().map(|(p, s)| (p, s.as_str())),
            |module| demand.contains_key(module),
            |module, exported, path, original| {
                path == selected
                    && original == selected_name
                    && demand
                        .get(module)
                        .is_some_and(|names| names.contains(exported))
            },
            budget,
        )
    }

    fn matches(base: &Path, accepts: impl Fn(&Path) -> bool) -> bool {
        if base.extension().is_some() {
            accepts(base)
        } else {
            accepts(&base.with_extension("ts")) || accepts(&base.with_extension("tsx"))
        }
    }

    pub fn build<'a>(
        root: &Path,
        sources: impl Iterator<Item = (&'a PathBuf, &'a str)>,
        imported: impl Fn(&Path) -> bool,
        needed: impl Fn(&Path, &str, &Path, &str) -> bool,
        budget: &mut ScanBudget,
    ) -> (Self, Option<&'static str>) {
        let sources: BTreeMap<_, _> = sources.map(|(p, s)| (p.as_path(), s)).collect();
        let mut result = Self::default();
        let mut unresolved = None;
        let outcome = (|| -> Result<(), &'static str> {
            for (&module, &source) in &sources {
                if !imported(module)
                    || !matches!(
                        module.extension().and_then(|e| e.to_str()),
                        Some("ts" | "tsx")
                    )
                    || !source.contains("export")
                    || !source.contains("from")
                {
                    continue;
                }
                let Ok(tree) = local_import::import_tree(module, source) else {
                    continue;
                };
                for statement in tree
                    .root_node()
                    .named_children(&mut tree.root_node().walk())
                {
                    budget.visit(1)?;
                    if statement.kind() != "export_statement" {
                        continue;
                    }
                    let Some(base) = statement
                        .child_by_field_name("source")
                        .and_then(|token| {
                            crate::declarations::module_specifier(&source[token.byte_range()])
                        })
                        .and_then(|specifier| local_import::target_path(module, &specifier))
                    else {
                        continue;
                    };
                    for item in nodes(statement).filter(|n| n.kind() == "export_specifier") {
                        let Some(original) = item.child_by_field_name("name") else {
                            continue;
                        };
                        let exported = &source[item
                            .child_by_field_name("alias")
                            .unwrap_or(original)
                            .byte_range()];
                        let name = &source[original.byte_range()];
                        if exported.len() > budget.max_label
                            || name.len() > budget.max_label
                            || result.get(module, exported).is_some()
                            || !Self::matches(&base, |path| needed(module, exported, path, name))
                        {
                            continue;
                        }
                        // The forward resolver checks competing declarations across
                        // the module. Charge repeated names against the same budget.
                        budget.visit(source.len())?;
                        if conflicts(tree.root_node(), source).contains(exported)
                            || !budget.config_allows(root, module)?
                        {
                            unresolved = Some("ambiguous or unsupported named re-export");
                            continue;
                        }
                        let mut exhausted = None;
                        let hop = local_import::named_reexport(
                            root,
                            module,
                            source,
                            &tree,
                            exported,
                            |path| sources.contains_key(path),
                            |path| {
                                budget.unique_import(root, path).unwrap_or_else(|reason| {
                                    exhausted = Some(reason);
                                    false
                                })
                            },
                        );
                        if let Some(reason) = exhausted {
                            return Err(reason);
                        }
                        let Ok(Some(link)) = hop else {
                            unresolved = Some("ambiguous or unsupported named re-export");
                            continue;
                        };
                        if !needed(module, exported, &link.path, &link.name) {
                            continue;
                        }
                        let terminal = sources[link.path.as_path()];
                        budget.visit(terminal.len())?;
                        let Ok(tree) = local_import::import_tree(&link.path, terminal) else {
                            continue;
                        };
                        if !local_import::is_direct_reexport_destination(
                            &tree, terminal, &link.name,
                        ) {
                            continue;
                        }
                        budget.retain_edge(exported)?;
                        result.0.entry(module.to_owned()).or_default().insert(
                            exported.to_owned(),
                            Hop {
                                module: Rc::from(module),
                                span: link.span,
                                path: Rc::from(link.path),
                                name: link.name,
                            },
                        );
                    }
                }
            }
            Ok(())
        })();
        (result, outcome.err().or(unresolved))
    }
}

#[cfg(test)]
mod import_span_tests {
    use super::*;

    #[test]
    fn reference_import_span_exhaustion_consumes_remaining_visits() {
        let sources = BTreeMap::from([(
            PathBuf::from("read.ts"),
            "import { value } from './provider'; export const v = value;".to_owned(),
        )]);
        let mut session = exclusions::Session::default();
        for cached in [false, true, true] {
            let mut budget = ScanBudget {
                visits: Some(1),
                ..ScanBudget::new()
            };
            let (_, reason) = Hops::references(
                Path::new("."),
                &sources,
                Path::new("provider.ts"),
                "value",
                &mut budget,
                cached.then_some(&mut session),
            );
            assert_eq!(reason, Some("caller analysis exceeds AST visit budget"));
            assert_eq!(budget.visits, Some(0));
        }
    }

    #[test]
    fn reference_import_span_reuse() {
        let mut session = exclusions::Session::default();
        let source = "import { value } from './provider';";
        let dialect = crate::declarations::Dialect::from_path(Path::new("a.ts")).unwrap();
        assert!(session.import_spans(dialect, source).is_some());
        assert!(session.import_spans(dialect, source).is_some());
        assert_eq!(session.import_span_hits(), 1);
        assert!(
            session
                .import_spans(dialect, "import { other } from './provider';")
                .is_some()
        );
        let javascript = crate::declarations::Dialect::from_path(Path::new("a.js")).unwrap();
        assert!(session.import_spans(javascript, source).is_some());
        assert_eq!(session.import_span_hits(), 1);
        let mut fresh = exclusions::Session::default();
        assert!(fresh.import_spans(dialect, source).is_some());
        assert_eq!(fresh.import_span_hits(), 0);
        assert!(
            session
                .import_spans(dialect, "import { broken from")
                .is_none()
        );
    }
}
