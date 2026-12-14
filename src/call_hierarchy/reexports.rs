//! Request-local evidence for one explicit TypeScript forwarding statement.
use super::*;
use crate::local_import::use_site::nodes;

#[derive(Clone)]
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
        Self::matches(&base, |path| self.get(path, name).is_some())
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
        needed: impl Fn(&Path, &str, &Path, &str) -> bool,
        budget: &mut ScanBudget,
    ) -> Result<Self, &'static str> {
        let sources: BTreeMap<_, _> = sources.map(|(p, s)| (p.as_path(), s)).collect();
        let mut result = Self::default();
        for (&module, &source) in &sources {
            if !matches!(
                module.extension().and_then(|e| e.to_str()),
                Some("ts" | "tsx")
            ) || !source.contains("export")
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
                    if !budget.config_allows(root, module)? {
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
                    let Ok(Some(link)) = hop else { continue };
                    if !needed(module, exported, &link.path, &link.name) {
                        continue;
                    }
                    let terminal = sources[link.path.as_path()];
                    budget.visit(terminal.len())?;
                    let Ok(tree) = local_import::import_tree(&link.path, terminal) else {
                        continue;
                    };
                    if !local_import::is_direct_reexport_destination(&tree, terminal, &link.name) {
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
        Ok(result)
    }
}
