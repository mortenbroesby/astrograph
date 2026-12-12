//! Compare bounded caller routes from one committed and one live source inventory.

use super::*;
use crate::call_hierarchy::analysis::analyze_snapshot_with_budget;
use crate::{changed_symbols, committed_source};
use std::io::ErrorKind;

const MAX_FILES: usize = 256;
const MAX_LIVE_ENTRIES: usize = 4096;
const MAX_SOURCE_BYTES: usize = 16 * 1024 * 1024;
type Observation = Result<Option<String>, ()>;

fn read(root: &Path, revision: Option<&str>, path: &Path) -> Observation {
    if let Some(revision) = revision {
        return committed_source::read_at(root, revision, path).map_err(|_| ());
    }
    match root.join(path).symlink_metadata() {
        Ok(_) => search::read_source(root, path).map(Some).ok_or(()),
        Err(error) if error.kind() == ErrorKind::NotFound => Ok(None),
        Err(_) => Err(()),
    }
}

fn source_paths(raw: &str) -> BTreeSet<PathBuf> {
    raw.split_terminator('\0')
        .map(Path::new)
        .filter(|path| source_extension(path))
        .map(Path::to_owned)
        .collect()
}

fn index_paths(root: &Path) -> Option<BTreeSet<PathBuf>> {
    // Enumerate only names. Worktree comparisons use the bytes checked below
    // and must never refresh the index or run Git's content conversion.
    let entries = committed_source::git_paths(root, &["ls-files", "--cached", "-z", "--"])?;
    Some(source_paths(&entries))
}

fn ancestors(path: &Path) -> impl Iterator<Item = &Path> {
    path.ancestors()
        .skip(1)
        .take_while(|part| !part.as_os_str().is_empty())
}

fn live_absent(root: &Path, path: &Path) -> bool {
    matches!(root.join(path).symlink_metadata(), Err(error) if error.kind() == ErrorKind::NotFound)
        && ancestors(path).all(|ancestor| match root.join(ancestor).symlink_metadata() {
            Ok(metadata) => metadata.is_dir(),
            Err(error) => error.kind() == ErrorKind::NotFound,
        })
}

fn live_paths(root: &Path) -> Option<BTreeSet<PathBuf>> {
    let (paths, partial) = walker::discover_bounded(root, MAX_LIVE_ENTRIES).ok()?;
    (!partial).then(|| paths.into_iter().filter(|p| source_extension(p)).collect())
}

struct Version<'a> {
    query: Query<'a>,
    index: ReverseIndex,
    inputs: BTreeMap<PathBuf, Observation>,
    incomplete: bool,
}

impl<'a> Version<'a> {
    fn new(root: &'a Path, revision: Option<&'a str>, paths: &BTreeSet<PathBuf>) -> Self {
        let mut query = Query {
            root,
            paths: Vec::new(),
            files: BTreeMap::new(),
            unavailable: BTreeSet::new(),
            budget: ScanBudget::new(),
            bytes: 0,
        };
        let mut incomplete = false;
        for path in paths {
            if path.to_str().is_none() {
                incomplete = true;
                continue;
            }
            if let Some(revision) = revision
                && !committed_source::eligible_at(root, revision, path)
            {
                incomplete = true;
                continue;
            }
            let Ok(Some(source)) = read(root, revision, path) else {
                incomplete = true;
                continue;
            };
            query.bytes += source.len();
            if query.bytes > MAX_SOURCE_BYTES {
                incomplete = true;
                break;
            }
            match analyze_snapshot_with_budget(root, path, source, &mut query.budget) {
                Ok(Some(file)) => {
                    query.files.insert(path.clone(), file);
                }
                Ok(None) => incomplete = true,
                Err(_) => {
                    incomplete = true;
                    break;
                }
            }
        }
        let mut inputs = BTreeMap::new();
        let mut input_bytes = 0;
        let mut observe = |path: &Path| {
            if let Some(observation) = inputs.get(path) {
                return Clone::clone(observation);
            }
            if inputs.len() >= 512 || input_bytes >= 2 * 1024 * 1024 {
                return Err(());
            }
            let observation = read(root, revision, path);
            if let Ok(Some(source)) = &observation {
                input_bytes += source.len();
            }
            inputs.insert(path.to_owned(), observation.clone());
            observation
        };
        let index = reverse_index(&query, |importer, target| {
            if !target.via_import {
                return true;
            }
            target.snapshot_package.is_none()
                && local_import::config_allows_source(importer, &mut observe)
                && (!crate::declarations::Dialect::from_path(importer)
                    .is_some_and(|dialect| dialect.is_typescript())
                    || typescript_substitutes(&target.path)
                        .iter()
                        .all(|ext| observe(&target.path.with_extension(ext)) == Ok(None)))
        });
        Self {
            query,
            index,
            inputs,
            incomplete,
        }
    }

    fn source(&self, path: &Path, absent: bool) -> Result<&str, ()> {
        if let Some(file) = self.query.files.get(path) {
            return Ok(&file.source);
        }
        // An excluded or unreadable path cannot establish an added or removed symbol.
        absent.then_some("").ok_or(())
    }

    fn impact(&self, path: &Path, name: &str, evidence: &Value, depth: usize) -> Value {
        if evidence.is_null() {
            return Value::Null;
        }
        let mut value = empty(depth);
        let selected = self.query.files.get(path).and_then(|file| {
            let mut candidates = file
                .functions
                .iter()
                .filter(|f| f.has_name(&file.source, name));
            match (candidates.next(), candidates.next()) {
                (Some(f), None)
                    if f.supported
                        && evidence["start_byte"].as_u64() == Some(u64::from(f.span.start))
                        && evidence["end_byte"].as_u64() == Some(u64::from(f.span.end)) =>
                {
                    Some(Key {
                        path: path.to_owned(),
                        start: f.span.start,
                        end: f.span.end,
                    })
                }
                _ => None,
            }
        });
        if let Some(key) = selected {
            value = collect_routes(&self.query, key, depth, &self.index, &mut BTreeMap::new());
            if self.incomplete {
                partial(
                    &mut value,
                    "some source files are unavailable or outside analysis bounds",
                );
            }
        } else {
            partial(
                &mut value,
                "declaration identity is ambiguous or unsupported",
            );
        }
        value
            .as_object_mut()
            .expect("impact object")
            .remove("limits");
        value
    }

    fn current(&self) -> bool {
        self.query.current()
            && self
                .inputs
                .iter()
                .all(|(path, observed)| read(self.query.root, None, path) == *observed)
    }
}

fn unavailable(revision: &str, budget: usize, mcp: bool, reason: &str) -> Value {
    changed_symbols::bounded(
        json!({
            "status":"incomplete", "source_coverage":"partial", "reason":reason,
            "before_revision":revision, "changes":[], "change_count":0,
        }),
        std::iter::empty(),
        budget,
        mcp,
    )
}

pub(crate) fn lookup(root: &Path, args: &Value, mcp: bool) -> Result<Value, String> {
    let object = args.as_object().ok_or("expected arguments object")?;
    if object
        .keys()
        .any(|k| !["repo", "max_depth", "max_result_bytes"].contains(&k.as_str()))
    {
        return Err("unknown change-impact argument".into());
    }
    let repo = args["repo"]
        .as_str()
        .filter(|s| s.len() <= 4096)
        .ok_or("expected repo")?;
    if !repository_matches(root, repo) {
        return Err("repo must identify the active checkout".into());
    }
    let depth = args
        .get("max_depth")
        .map(|v| {
            v.as_u64()
                .filter(|n| (1..=2).contains(n))
                .ok_or("max_depth must be 1–2")
        })
        .transpose()?
        .unwrap_or(2) as usize;
    let budget = args
        .get("max_result_bytes")
        .map(|v| {
            v.as_u64()
                .and_then(|n| u32::try_from(n).ok())
                .filter(|n| *n >= crate::response::MIN_RESULT_BYTES)
                .ok_or("invalid max_result_bytes")
        })
        .transpose()?
        .unwrap_or(16384)
        .min(1024 * 1024) as usize;

    let revision = committed_source::revision(root)?;
    let Some(live) = live_paths(root) else {
        return Ok(unavailable(
            &revision,
            budget,
            mcp,
            "live source discovery is incomplete or exceeds 4096 entries",
        ));
    };
    let Some(indexed) = index_paths(root) else {
        return Ok(unavailable(
            &revision,
            budget,
            mcp,
            "Git index inventory unavailable or exceeds bounds",
        ));
    };
    let Some(committed_tree) = committed_source::paths_at(root, &revision) else {
        return Ok(unavailable(
            &revision,
            budget,
            mcp,
            "historical source inventory unavailable or exceeds bounds",
        ));
    };
    // Recursive Git tree listing includes every non-directory entry. Any
    // such ancestor blocks an ordinary source path even if the leaf is absent.
    let committed_entries: BTreeSet<_> = committed_tree
        .split_terminator('\0')
        .map(Path::new)
        .collect();
    let committed = source_paths(&committed_tree);
    let paths: BTreeSet<_> = committed.union(&live).chain(&indexed).collect();
    if paths.len() > MAX_FILES {
        return Ok(unavailable(
            &revision,
            budget,
            mcp,
            "comparison exceeds 256 distinct JS/TS paths",
        ));
    }
    let before = Version::new(root, Some(&revision), &committed);
    let after = Version::new(root, None, &live);
    let mut incomplete = before.incomplete
        || after.incomplete
        || before.index.unresolved > 0
        || after.index.unresolved > 0;
    let mut changes = Vec::new();
    let mut declaration_bytes = 0usize;
    let missing_live: BTreeMap<_, _> = paths
        .iter()
        .copied()
        .filter(|p| !live.contains(*p))
        .map(|path| (path, live_absent(root, path)))
        .collect();
    'paths: for path in paths {
        let missing_before = !committed.contains(path)
            && !ancestors(path).any(|ancestor| committed_entries.contains(ancestor));
        let missing_after = missing_live.get(path).copied().unwrap_or(false);
        let (Ok(old), Ok(new)) = (
            before.source(path, missing_before),
            after.source(path, missing_after),
        ) else {
            incomplete = true;
            continue;
        };
        if old == new {
            continue;
        }
        match changed_symbols::compare_sources(root, path, old, new) {
            Ok((rows, ambiguous)) => {
                incomplete |= ambiguous;
                for row in rows {
                    declaration_bytes += crate::response::outline_row_bytes(&row, mcp);
                    changes.push((path, row));
                    // Even without routes, the last whole row cannot fit.
                    if declaration_bytes > budget {
                        break 'paths;
                    }
                }
            }
            Err(_) => incomplete = true,
        }
    }
    let result = changed_symbols::bounded(
        json!({
            "status":if incomplete {"incomplete"} else {"resolved"},
            "source_coverage":if incomplete {"partial"} else {"supported_subset"},
            "before_revision":revision, "changes":[], "change_count":0,
        }),
        changes.into_iter().map(|(path, mut row)| {
            let name = row["name"].as_str().expect("changed function name");
            let old = before.impact(path, name, &row["before"], depth);
            let new = after.impact(path, name, &row["after"], depth);
            row["path"] = json!(path);
            row["impact"] = json!({"before":old, "after":new});
            row
        }),
        budget,
        mcp,
    );
    if index_paths(root).as_ref() != Some(&indexed)
        || live_paths(root).as_ref() != Some(&live)
        || !after.current()
        || missing_live
            .iter()
            .any(|(path, observed)| live_absent(root, path) != *observed)
    {
        return Ok(unavailable(
            &revision,
            budget,
            mcp,
            "current inputs changed during comparison; retry",
        ));
    }
    Ok(result)
}
