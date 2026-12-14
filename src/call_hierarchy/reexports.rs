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

pub(super) struct Hop {
    pub module: Rc<Path>,
    pub span: Span,
    pub path: Rc<Path>,
    pub name: String,
}

#[derive(Default)]
pub(super) struct Hops(BTreeMap<PathBuf, BTreeMap<String, Hop>>);

impl Hops {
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
        Self::candidates(base).any(|path| self.get(&path, name).is_some())
    }

    // Mirror import_path for the consumer, including dotted stems. This only
    // collects possible modules. Normal resolution still proves uniqueness.
    fn candidates(base: PathBuf) -> impl Iterator<Item = PathBuf> {
        let explicit = source_extension(&base);
        ["", ".ts", ".tsx"]
            .into_iter()
            .filter(move |s| s.is_empty() == explicit)
            .map(move |suffix| {
                let mut path = base.as_os_str().to_owned();
                path.push(suffix);
                PathBuf::from(path)
            })
    }

    pub fn references(
        root: &Path,
        sources: &BTreeMap<PathBuf, String>,
        selected: &Path,
        name: &str,
        budget: &mut ScanBudget,
    ) -> (Self, Option<&'static str>) {
        use crate::declarations::{Dialect, parse_javascript};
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
            let Some(tree) = Dialect::from_path(importer).and_then(|d| parse_javascript(source, d))
            else {
                continue;
            };
            for statement in tree
                .root_node()
                .named_children(&mut tree.root_node().walk())
            {
                if statement.kind() != "import_statement" || analysis::token(statement, "type") {
                    continue;
                }
                let Some(base) = statement
                    .child_by_field_name("source")
                    .and_then(|token| {
                        crate::declarations::module_specifier(&source[token.byte_range()])
                    })
                    .and_then(|spec| local_import::target_path(importer, &spec))
                else {
                    continue;
                };
                for candidate in Self::candidates(base) {
                    let module = candidate.as_path();
                    if module != selected && !possible.contains(module) {
                        continue;
                    };
                    if module == importer {
                        continue;
                    }
                    for node in nodes(statement) {
                        if let Err(reason) = budget.visit(1) {
                            return (Self::default(), Some(reason));
                        }
                        if node.kind() == "import_specifier"
                            && !analysis::token(node, "type")
                            && let Some(token) = node.child_by_field_name("name")
                            && let Some(imported) = identifier_name(&source[token.byte_range()])
                        {
                            if module == selected {
                                // Keep the existing direct lookup ahead of optional
                                // forwarding work. The normal scan checks this cached
                                // decision and reports exhaustion in source order.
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
