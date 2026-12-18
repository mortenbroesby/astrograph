//! Request-local scheduling hints. Only full binding analysis can prove an edge.
use super::syntax::charge;
use super::*;
use crate::declarations::{self, Dialect};
use crate::local_import::use_site::identifier_name;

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

    pub(super) fn discover(
        query: &mut Query<'_>,
        mut session: Option<&mut syntax::Session>,
    ) -> Self {
        let mut index = Self::new(query.paths.len());
        for id in 0..query.paths.len() {
            if query.budget.stopped.is_some() {
                break;
            }
            let path = query.paths[id].clone();
            // The already verified target can itself forward a second-hop
            // declaration. Index its snapshot too, without rebinding it.
            if let Some(file) = query.files.get(&path) {
                if let Err(reason) = index.scan(
                    id,
                    &query.paths,
                    &file.source,
                    true,
                    &mut query.budget,
                    session.as_deref_mut(),
                ) {
                    query.budget.stopped = Some(reason);
                }
                index.pending.remove(&id);
                continue;
            }
            let Some(source) = query.read_snapshot(&path) else {
                continue;
            };
            match index.scan(
                id,
                &query.paths,
                &source,
                false,
                &mut query.budget,
                session.as_deref_mut(),
            ) {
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
        session: Option<&mut syntax::Session>,
    ) -> Result<bool, &'static str> {
        let path = &paths[id];
        let Some(dialect) = Dialect::from_path(path) else {
            return Ok(false);
        };
        let Some(record) = syntax::read(dialect, source, budget, session)? else {
            return Ok(false);
        };
        for statement in &record.statements {
            budget.visit(1)?;
            let forwarding = statement.forwarding;
            let Some(specifier) = statement
                .specifier
                .and_then(|s| declarations::module_specifier(s.source_text(source)))
            else {
                continue;
            };
            let providers: Vec<_> = if let Some(base) = local_import::target_path(path, &specifier)
            {
                let candidates = import_candidates(base, SOURCE_SUFFIXES)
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
            let mut first_binding = true;
            let mut charged = 0;
            let mut cutoff = false;
            for &(position, original, forwarded) in &statement.bindings {
                charge(budget, position - charged)?;
                charged = position;
                let hint = Hint {
                    consumer: id,
                    original,
                    forwarded,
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
                                .get_or_insert_with(|| (path.clone(), statement.start));
                            cutoff = true;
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
            if !cutoff {
                charge(budget, statement.visits - charged)?;
            }
        }
        if record.pending {
            self.pending.insert(id);
        } else if record.imports && !selected {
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
                analyze(query, id, Demand::Calls);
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
            analyze(query, id, Demand::Calls);
        }
        // A call-free importer can itself provide a declaration. Resolve those
        // providers first, then validate imports only in the remaining files.
        materialize_destinations(query);
        for id in self.accounting {
            if query.budget.stopped.is_some() {
                break;
            }
            if query.files[&query.paths[id]].deferred {
                analyze(query, id, Demand::Imports);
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
        callbacks: Vec::new(),
        references: Vec::new(),
        unresolved_imports: 0,
    }
}

fn matches_name(hint: &Hint, source: &str, wanted: &BTreeSet<&str>) -> bool {
    identifier_name(hint.original.source_text(source))
        .is_some_and(|name| wanted.contains(name.as_ref()))
}

fn analyze(query: &mut Query<'_>, id: usize, demand: Demand<'_>) {
    let path = query.paths[id].clone();
    let source = query.files[&path].source.clone();
    query.analyze_source(&path, source, ImportMode::Impact, demand);
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::local_import::use_site::nodes;

    #[test]
    fn impact_session_reuse() {
        let paths = ["a/client.ts", "a/lib.ts", "b/client.ts", "b/lib.ts"].map(PathBuf::from);
        let source = "import { run } from './lib';";
        let scan = |id, text: &str, session: &mut syntax::Session| {
            let mut index = Candidates::new(paths.len());
            let mut budget = ScanBudget::new();
            assert!(
                index
                    .scan(id, &paths, text, false, &mut budget, Some(session))
                    .unwrap()
            );
            index.incoming.iter().map(Vec::len).collect::<Vec<_>>()
        };
        let mut session = syntax::Session::default();
        assert_eq!(scan(0, source, &mut session), [0, 1, 0, 0]);
        assert_eq!(scan(2, source, &mut session), [0, 0, 0, 1]);
        assert_eq!(session.hits, 1);
        assert_eq!(
            scan(0, &source.replace("./lib", "./alt"), &mut session),
            [0; 4]
        );
        assert_eq!(session.hits, 1);
        let mut fresh = syntax::Session::default();
        assert_eq!(scan(0, source, &mut fresh), [0, 1, 0, 0]);
        assert_eq!(fresh.hits, 0);
    }

    #[test]
    fn impact_session_preserves_visit_cutoffs() {
        let paths = ["a.ts", "lib.ts"].map(PathBuf::from);
        let source = "import { skip } from './absent'; export { f as g, h } from './lib';";
        let tree =
            declarations::parse_javascript(source, Dialect::from_path(&paths[0]).unwrap()).unwrap();
        let named = |n: &tree_sitter::Node<'_>| n.is_named() && !n.is_extra();
        let initial = nodes(tree.root_node()).filter(named).count();
        let export = tree.root_node().named_child(1).unwrap();
        let mut positions = Vec::new();
        let mut total = initial + 2; // The absent provider costs only the statement visit.
        for node in nodes(export).filter(named) {
            total += 1;
            if node.kind() == "export_specifier" {
                positions.push(total);
            }
        }
        assert_eq!(positions.len(), 2);
        let mut warm = syntax::Session::default();
        for left in (0..=total + 1).rev() {
            for cache in [None, Some(&mut warm)] {
                let mut index = Candidates::new(2);
                let mut budget = ScanBudget {
                    visits: Some(left),
                    ..ScanBudget::new()
                };
                let result = index.scan(0, &paths, source, false, &mut budget, cache);
                assert_eq!(result.is_ok(), left >= total);
                assert_eq!(budget.visits, Some(left.saturating_sub(total)));
                assert_eq!(
                    index.incoming[1].len(),
                    positions.iter().filter(|&&p| p <= left).count()
                );
            }
        }
        assert_eq!(warm.hits, total + 1);
    }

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
        assert_eq!(
            index.scan(0, &paths, source, false, &mut budget, None),
            Ok(true)
        );
        assert_eq!(budget.visits, Some(0));
        assert!(index.pending.is_empty());
        budget.visits = Some(count - 1);
        assert_eq!(
            index.scan(0, &paths, source, false, &mut budget, None),
            Err("caller analysis exceeds AST visit budget")
        );
        budget.visits = None;
        assert_eq!(
            index.scan(0, &paths, source, false, &mut budget, None),
            Ok(true)
        );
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
        index
            .scan(0, &paths, selected, true, &mut budget, None)
            .unwrap();
        let rejected = "import { a } from 'pkg/sub'; import { b } from 'pkg/sub'; eval(code)";
        assert_eq!(
            index.scan(1, &paths, rejected, false, &mut budget, None),
            Ok(false)
        );
        assert!(index.packages.is_empty());
        assert!(budget.impact_package_cutoff.is_none());
        let prefix = "import { type T } from 'pkg/sub'; import { a, b } from 'pkg/sub'; ";
        let source = format!("{prefix}import {{ late }} from 'pkg/sub';");
        index
            .scan(1, &paths, &source, false, &mut budget, None)
            .unwrap();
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
            assert_eq!(
                index.scan(id, &paths, source, false, &mut budget, None),
                Ok(true)
            );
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
