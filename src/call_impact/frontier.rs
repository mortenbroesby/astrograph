//! Request-local scheduling hints. Only full binding analysis can prove an edge.
use super::*;
use crate::declarations::{self, Dialect};
use crate::local_import::use_site::{identifier_name, nodes};

// Store spans in the checked snapshot instead of copying identifier strings.
// The original import name identifies a possible destination. A forwarder
// supplies the public spelling for the next lookup without spending a hop.
#[derive(Clone, Copy)]
struct Hint {
    consumer: usize,
    original: Span,
    forwarded: Option<Span>,
}

type Names<'a> = BTreeMap<usize, BTreeSet<&'a str>>;

pub(super) struct Candidates {
    incoming: Vec<Vec<Hint>>,
    packages: Vec<Hint>,
    package_statements: usize,
    pending: BTreeSet<usize>,
    accounting: BTreeSet<usize>,
}

impl Candidates {
    fn new(count: usize) -> Self {
        Self {
            incoming: (0..count).map(|_| Vec::new()).collect(),
            packages: Vec::new(),
            package_statements: 0,
            pending: BTreeSet::new(),
            accounting: BTreeSet::new(),
        }
    }

    pub(super) fn discover(query: &mut Query<'_>) -> Self {
        let mut index = Self::new(query.paths.len());
        for id in 0..query.paths.len() {
            if query.budget.stopped.is_some() {
                break;
            }
            let path = query.paths[id].clone();
            // The already verified target can itself forward a second-hop
            // declaration. Index its snapshot too, without rebinding it.
            if let Some(file) = query.files.get(&path) {
                if let Err(reason) =
                    index.scan(id, &query.paths, &file.source, true, &mut query.budget)
                {
                    query.budget.stopped = Some(reason);
                }
                index.pending.remove(&id);
                continue;
            }
            let Some(source) = query.read_snapshot(&path) else {
                continue;
            };
            match index.scan(id, &query.paths, &source, false, &mut query.budget) {
                Ok(true) => {
                    query.files.insert(path, deferred(source));
                }
                Ok(false) => {
                    query.unavailable.insert(path);
                }
                Err(reason) => query.budget.stopped = Some(reason),
            }
        }
        index
    }

    fn scan(
        &mut self,
        id: usize,
        paths: &[PathBuf],
        source: &str,
        selected: bool,
        budget: &mut ScanBudget,
    ) -> Result<bool, &'static str> {
        let path = &paths[id];
        let Some(tree) = Dialect::from_path(path)
            .and_then(|dialect| declarations::parse_javascript(source, dialect))
        else {
            return Ok(false);
        };
        let root = tree.root_node();
        let mut needs_proof = root.has_error();
        let mut has_imports = false;
        let mut statements = Vec::new();
        for node in nodes(root).filter(|n| n.is_named() && !n.is_extra()) {
            budget.visit(1)?;
            // Reject the whole file before reserving package lookups, even
            // when the dynamic scope appears after the imports.
            if analysis::dynamic_scope(node, source) {
                return Ok(false);
            }
            let forwarding = match node.kind() {
                "call_expression" | "export_specifier" => {
                    needs_proof = true;
                    continue;
                }
                "import_statement" => false,
                "export_statement" if node.child_by_field_name("source").is_some() => true,
                _ => continue,
            };
            if forwarding {
                needs_proof = true;
            } else {
                has_imports = true;
            }
            statements.push((node, forwarding));
        }
        for (node, forwarding) in statements {
            budget.visit(1)?;
            // Keep the file in the accounting pass. Only value bindings
            // can justify prioritizing it for a call.
            if analysis::token(node, "type") {
                continue;
            }
            let Some(specifier) = node
                .child_by_field_name("source")
                .and_then(|n| source.get(n.byte_range()))
                .and_then(declarations::module_specifier)
            else {
                continue;
            };
            let providers: Vec<_> = if let Some(base) = local_import::target_path(path, &specifier)
            {
                let candidates = import_candidates(base)
                    .filter_map(|candidate| paths.binary_search(&candidate).ok())
                    .collect::<Vec<_>>();
                if candidates.is_empty() {
                    continue;
                }
                candidates
            } else if !selected
                && !forwarding
                && local_import::supported_package_subpath(&specifier)
            {
                Vec::new()
            } else {
                continue;
            };
            let kind = if forwarding {
                "export_specifier"
            } else {
                "import_specifier"
            };
            let mut first_binding = true;
            for item in nodes(node).filter(|n| n.is_named() && !n.is_extra()) {
                budget.visit(1)?;
                if item.kind() != kind || analysis::token(item, "type") {
                    continue;
                }
                let Some(name) = item.child_by_field_name("name") else {
                    continue;
                };
                let span = |n: tree_sitter::Node<'_>| {
                    Span::new(n.start_byte() as u32, n.end_byte() as u32)
                };
                let hint = Hint {
                    consumer: id,
                    original: span(name),
                    forwarded: forwarding
                        .then(|| span(item.child_by_field_name("alias").unwrap_or(name))),
                };
                if providers.is_empty() {
                    // Freeze the lookup window in source order before priority
                    // work can reach a later file (even via a relative edge).
                    // Selection has already spent its own package lookups.
                    if first_binding {
                        if self.package_statements + budget.package_imports >= PACKAGE_IMPORT_LIMIT
                        {
                            budget
                                .impact_package_cutoff
                                .get_or_insert_with(|| (path.clone(), node.start_byte()));
                            break;
                        }
                        self.package_statements += 1;
                        first_binding = false;
                    }
                    self.packages.push(hint);
                }
                for &provider in &providers {
                    self.incoming[provider].push(hint);
                }
            }
        }
        if needs_proof {
            self.pending.insert(id);
        } else if has_imports && !selected {
            self.accounting.insert(id);
        }
        Ok(true)
    }

    fn consumers(
        &self,
        paths: &[PathBuf],
        files: &BTreeMap<PathBuf, File>,
        names: &Names<'_>,
        budget: &mut ScanBudget,
    ) -> Result<BTreeSet<usize>, &'static str> {
        let mut ids = BTreeSet::new();
        let mut aliases = Names::new();
        // One supported forwarding step. Resolve names against the original
        // bytes, including escaped imports. The binding analyzer checks scope.
        for (&provider, wanted) in names {
            budget.visit(1)?;
            for hint in &self.incoming[provider] {
                budget.visit(1)?;
                let source = &files[&paths[hint.consumer]].source;
                if !matches_name(hint, source, wanted) {
                    continue;
                }
                ids.insert(hint.consumer);
                if let Some(alias) = hint.forwarded {
                    aliases
                        .entry(hint.consumer)
                        .or_default()
                        .insert(alias.source_text(source));
                }
            }
        }
        for (provider, wanted) in aliases {
            for hint in &self.incoming[provider] {
                budget.visit(1)?;
                if hint.forwarded.is_none()
                    && matches_name(hint, &files[&paths[hint.consumer]].source, &wanted)
                {
                    ids.insert(hint.consumer);
                }
            }
        }
        // Package placement is proven only by the bounded manifest resolver.
        if !self.packages.is_empty() {
            let wanted = names.values().flatten().copied().collect();
            for hint in &self.packages {
                budget.visit(1)?;
                if matches_name(hint, &files[&paths[hint.consumer]].source, &wanted) {
                    ids.insert(hint.consumer);
                }
            }
        }
        Ok(ids)
    }

    pub(super) fn expand(
        &mut self,
        query: &mut Query<'_>,
        frontier: &BTreeSet<Key>,
    ) -> Result<(), &'static str> {
        if query.budget.stopped.is_some() {
            return Ok(());
        }
        let mut names = Names::new();
        for (path, name) in frontier_names(&query.files, frontier) {
            if let Ok(id) = query.paths.binary_search_by(|p| p.as_path().cmp(path)) {
                names.entry(id).or_default().insert(name);
            }
        }
        for id in self.consumers(&query.paths, &query.files, &names, &mut query.budget)? {
            if query.budget.stopped.is_some() {
                break;
            }
            if self.pending.remove(&id) {
                analyze(query, id, ImportMode::Impact);
            }
        }
        Ok(())
    }

    pub(super) fn finish(self, query: &mut Query<'_>) {
        // Disconnected calls still contribute to global unresolved counts.
        for id in self.pending {
            if query.budget.stopped.is_some() {
                break;
            }
            analyze(query, id, ImportMode::Impact);
        }
        // A call-free importer can itself provide a declaration. Resolve those
        // providers first, then validate imports only in the remaining files.
        materialize_destinations(query);
        for id in self.accounting {
            if query.budget.stopped.is_some() {
                break;
            }
            if query.files[&query.paths[id]].deferred {
                analyze(query, id, ImportMode::ImpactAccounting);
            }
        }
    }
}

fn deferred(source: String) -> File {
    File {
        deferred: true,
        source,
        functions: Vec::new(),
        edges: Vec::new(),
        references: Vec::new(),
        unresolved_imports: 0,
    }
}

fn matches_name(hint: &Hint, source: &str, wanted: &BTreeSet<&str>) -> bool {
    identifier_name(hint.original.source_text(source))
        .is_some_and(|name| wanted.contains(name.as_ref()))
}

fn analyze(query: &mut Query<'_>, id: usize, imports: ImportMode) {
    let path = query.paths[id].clone();
    let source = query.files[&path].source.clone();
    query.analyze_source(&path, source, imports);
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn call_free_typed_impact_charges_initial_traversal_only() {
        let source = "export {}; const a: number=1; const b=2;";
        let paths = [PathBuf::from("x.ts")];
        let tree =
            declarations::parse_javascript(source, Dialect::from_path(&paths[0]).unwrap()).unwrap();
        let count = nodes(tree.root_node())
            .filter(|n| n.is_named() && !n.is_extra())
            .count();
        let mut index = Candidates::new(1);
        let mut budget = ScanBudget {
            visits: Some(count),
            ..ScanBudget::new()
        };
        assert_eq!(index.scan(0, &paths, source, false, &mut budget), Ok(true));
        assert_eq!(budget.visits, Some(0));
        assert!(index.pending.is_empty());
        budget.visits = Some(count - 1);
        assert_eq!(
            index.scan(0, &paths, source, false, &mut budget),
            Err("caller analysis exceeds AST visit budget")
        );
        budget.visits = None;
        assert_eq!(index.scan(0, &paths, source, false, &mut budget), Ok(true));
    }

    #[test]
    fn package_priority_counts_statements_after_selection() {
        let paths = ["a.ts", "b.ts"].map(PathBuf::from);
        let mut index = Candidates::new(paths.len());
        let mut budget = ScanBudget {
            package_imports: PACKAGE_IMPORT_LIMIT - 1,
            ..ScanBudget::new()
        };
        let selected = "import { selected } from 'pkg/sub';";
        index.scan(0, &paths, selected, true, &mut budget).unwrap();
        let rejected = "import { a } from 'pkg/sub'; import { b } from 'pkg/sub'; eval(code)";
        assert_eq!(
            index.scan(1, &paths, rejected, false, &mut budget),
            Ok(false)
        );
        assert!(index.packages.is_empty());
        assert!(budget.impact_package_cutoff.is_none());
        let prefix = "import { type T } from 'pkg/sub'; import { a, b } from 'pkg/sub'; ";
        let source = format!("{prefix}import {{ late }} from 'pkg/sub';");
        index.scan(1, &paths, &source, false, &mut budget).unwrap();
        assert_eq!(index.packages.len(), 2);
        assert_eq!(
            budget.impact_package_cutoff,
            Some((paths[1].clone(), prefix.len()))
        );
        assert_eq!(budget.package_imports, PACKAGE_IMPORT_LIMIT - 1);
    }

    #[test]
    fn incoming_candidates_follow_modules_instead_of_all_imports() {
        let paths = [
            "a.ts",
            "barrel.ts",
            "entry.ts",
            "middle.ts",
            "other.ts",
            "target.ts",
        ]
        .map(PathBuf::from);
        let sources = [
            "import { target } from './other'; function decoy() { target() }",
            "export { target as perform } from './target'",
            "import { middle } from './middle'; function entry() { middle() }",
            "import { perform as run } from './barrel'; export function middle() { run() }",
            "export function target() {}",
            "export function target() {}",
        ];
        let mut index = Candidates::new(paths.len());
        let mut budget = ScanBudget::new();
        for (id, source) in sources.iter().enumerate() {
            assert_eq!(index.scan(id, &paths, source, false, &mut budget), Ok(true));
        }
        let files = paths
            .iter()
            .cloned()
            .zip(sources.map(|s| deferred(s.to_owned())))
            .collect();
        let select = |id, name, budget: &mut ScanBudget| {
            index.consumers(
                &paths,
                &files,
                &BTreeMap::from([(id, BTreeSet::from([name]))]),
                budget,
            )
        };
        assert_eq!(select(5, "target", &mut budget), Ok(BTreeSet::from([1, 3])));
        assert_eq!(select(3, "middle", &mut budget), Ok(BTreeSet::from([2])));
        budget.visits = Some(0);
        assert!(select(5, "target", &mut budget).is_err());
        assert!(index.pending.contains(&0));
    }
}
