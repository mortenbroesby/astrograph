use crate::{declarations, index, repository_inventory, search, walker};
use serde_json::json;
use std::path::Path;

pub(crate) const MAX_ENTRIES: usize = 4096;
const MAX_BYTES: usize = 8 * 1024 * 1024;

pub(crate) struct Automatic {
    checkout: repository_inventory::PreparedRoot,
    generation: repository_inventory::Generation,
}

impl Automatic {
    // Bind to the request's checkout, not whatever occupies the path at flush.
    pub(crate) fn capture(root: &Path) -> Option<Self> {
        if !index::enabled() {
            return None;
        }
        let checkout = repository_inventory::capture(root)?;
        let generation = repository_inventory::due_generation(&checkout)?;
        Some(Self {
            checkout,
            generation,
        })
    }

    pub(crate) fn run(self, root: &Path) {
        let _ = prepare(root, Some(self), |_| {});
    }
}

pub(crate) fn run(root: &Path) -> Result<serde_json::Value, String> {
    prepare(root, None, |_| {})
}

fn prepare(
    root: &Path,
    automatic: Option<Automatic>,
    mut before_batch: impl FnMut(bool),
) -> Result<serde_json::Value, String> {
    if !index::enabled() {
        return Ok(
            json!({"status":"unavailable","source_coverage":"partial","relationships":{"status":"unavailable"},"reason":"cache disabled","reused":0,"written":0,"unprepared":0}),
        );
    }
    let wait = if automatic.is_some() {
        std::time::Duration::ZERO
    } else {
        std::time::Duration::from_secs(3)
    };
    let Some(_coordination) = index::declaration_writer(root, wait) else {
        return Ok(
            json!({"status":"unavailable","source_coverage":"partial","relationships":{"status":"unavailable"},"reason":"preparation coordination unavailable","reused":0,"written":0,"unprepared":0}),
        );
    };
    let setup = || {
        let captured = repository_inventory::capture(root);
        let generation = if let Some(request) = automatic {
            // Recheck under the writer lock so concurrent cold clients coalesce.
            if captured.as_ref() != Some(&request.checkout)
                || repository_inventory::due_generation(&request.checkout)
                    != Some(request.generation)
            {
                return None;
            }
            request.generation
        } else {
            match &captured {
                Some(captured) => repository_inventory::generation_for(captured),
                None => repository_inventory::generation(root),
            }?
        };
        let _ = index::recycle(root, generation);
        let db = index::Index::declarations(root, true, generation)?;
        Some((captured, generation, db))
    };
    let Some((captured, generation, mut db)) = setup() else {
        return Ok(
            json!({"status":"unavailable","source_coverage":"partial","relationships":{"status":"unavailable"},"reason":"checkout or cache scope unavailable","reused":0,"written":0,"unprepared":0}),
        );
    };
    let (paths, mut partial) = walker::discover_bounded(root, MAX_ENTRIES)
        .map_err(|error| format!("preparing declaration index: {error}"))?;
    let clipped = partial;
    let mut bytes = 0;
    let mut counts = Counts::default();
    let mut batch = Batch::default();
    let mut relationships = crate::call_hierarchy::exclusions::shared::Preparation::default();
    let mut paths = paths.into_iter();
    let mut superseded = false;
    for path in paths.by_ref() {
        let Some(syntax) = declarations::declaration_source_type(&path) else {
            continue;
        };
        let js = declarations::Dialect::from_path(&path) == Some(syntax);
        if js {
            if relationships.inputs == 0 {
                relationships = crate::call_hierarchy::exclusions::shared::Preparation::new(
                    root,
                    captured.as_ref(),
                    generation,
                );
            }
            relationships.inputs += 1;
        }
        let Some(source) = search::read_source(root, &path) else {
            counts.unprepared += 1;
            continue;
        };
        if bytes + source.len() > MAX_BYTES {
            counts.unprepared += 1;
            continue;
        }
        bytes += source.len();
        let key = db.declaration_key(syntax, &source);
        if batch.rows.as_slice().iter().any(|row| row.key == key) {
            if js {
                relationships.inputs -= 1;
            }
            batch.duplicates += 1;
            continue;
        }
        let mut checked = None;
        let staged = db.stage_declaration(&source, syntax, |tree| {
            if js && relationships.active() {
                checked = Some(tree.clone());
            }
        });
        if js && staged.is_ok() {
            relationships.submit(path, syntax, source, checked);
        }
        match staged {
            Ok(None) => counts.reused += 1,
            Ok(Some(row)) => {
                if batch.rows.would_overflow(&row) {
                    before_batch(true);
                    if batch.flush(&db, &mut counts, &captured, generation) {
                        counts.unprepared += 1;
                        superseded = true;
                        break;
                    }
                }
                batch.rows.push(row);
                if batch.rows.full() {
                    before_batch(false);
                    if batch.flush(&db, &mut counts, &captured, generation) {
                        superseded = true;
                        break;
                    }
                }
            }
            Err(()) => counts.unprepared += 1,
        }
    }
    if !superseded {
        if !batch.rows.as_slice().is_empty() {
            before_batch(false);
        }
        superseded = batch.flush(&db, &mut counts, &captured, generation);
    }
    if superseded {
        for path in paths {
            if declarations::declaration_source_type(&path).is_some() {
                counts.unprepared += 1;
                relationships.inputs +=
                    usize::from(declarations::Dialect::from_path(&path).is_some());
            }
        }
        partial = true;
    }
    let Counts {
        written,
        reused,
        unprepared,
    } = counts;
    partial |= unprepared != 0;
    let preparation = repository_inventory::Preparation {
        status: if partial { "partial" } else { "complete" },
        source_coverage: if partial { "partial" } else { "complete" },
        reused,
        written,
        unprepared,
        generation,
    };
    let registered = !superseded
        && captured
            .as_ref()
            .is_some_and(|root| repository_inventory::record(root, preparation));
    let relationship_result =
        relationships.finish(registered, clipped, captured.as_ref(), generation);
    if registered && let Some(root) = captured.as_ref() {
        repository_inventory::record_relationships(root, generation, &relationship_result);
    }
    Ok(json!({
        "relationships":relationship_result,
        "status": preparation.status,
        "source_coverage": preparation.source_coverage,
        "reused": reused,
        "written": written,
        "unprepared": unprepared,
        "inventory": if registered { "recorded" } else { "unavailable" },
    }))
}

#[derive(Default)]
struct Counts {
    written: usize,
    reused: usize,
    unprepared: usize,
}

#[derive(Default)]
struct Batch {
    rows: index::PreparedRows,
    duplicates: usize,
    // Shared across flushes for this preparation only.
    slept_ms: u64,
}

impl Batch {
    fn discard_if_superseded(&mut self, superseded: bool, counts: &mut Counts) -> bool {
        if superseded && !self.rows.as_slice().is_empty() {
            counts.unprepared += self.rows.as_slice().len() + self.duplicates;
            self.rows.clear();
            self.duplicates = 0;
            return true;
        }
        false
    }

    fn flush(
        &mut self,
        db: &index::Index,
        counts: &mut Counts,
        captured: &Option<repository_inventory::PreparedRoot>,
        generation: repository_inventory::Generation,
    ) -> bool {
        if self.rows.as_slice().is_empty() {
            return false;
        }
        if self.discard_if_superseded(
            captured
                .as_ref()
                .is_some_and(|root| repository_inventory::superseded(root, generation)),
            counts,
        ) {
            return true;
        }
        if db.write_preparation_batch(self.rows.as_slice(), &mut self.slept_ms) {
            counts.written += self.rows.as_slice().len();
            counts.reused += self.duplicates;
        } else {
            counts.unprepared += self.rows.as_slice().len() + self.duplicates;
        }
        self.rows.clear();
        self.duplicates = 0;
        false
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn delayed_automatic_work_rejects_reset_or_replaced_checkout() {
        crate::test_cache::isolated(|dir| {
            let root = dir.join("delayed");
            std::fs::create_dir(&root).unwrap();
            let root = root.canonicalize().unwrap();
            let before_reset = Automatic::capture(&root).unwrap();
            assert_eq!(run(&root).unwrap()["inventory"], "recorded");
            assert_eq!(repository_inventory::reset(&root)["status"], "reset");
            before_reset.run(&root);
            assert!(repository_inventory::list(None)["roots"][0]["relationships"].is_null());

            let before_move = Automatic::capture(&root).unwrap();
            std::fs::rename(&root, dir.join("old")).unwrap();
            std::fs::create_dir(&root).unwrap();
            before_move.run(&root);
            assert_eq!(
                repository_inventory::list(None)["roots"][0]["selectable"],
                false
            );
            Automatic::capture(&root).unwrap().run(&root);
            assert_eq!(
                repository_inventory::list(None)["roots"][0]["selectable"],
                true
            );
        });
    }

    #[test]
    fn reset_between_batches_stops_and_accounts_for_pending_duplicates_and_tail() {
        crate::test_cache::isolated(|dir| {
            let root = dir.join("checkout");
            std::fs::create_dir(&root).unwrap();
            let root = root.canonicalize().unwrap();
            let initial = run(&root).unwrap();
            assert_eq!(initial["inventory"], "recorded");
            let receipt = &initial["relationships"];
            let listed = || repository_inventory::list(None)["roots"][0]["relationships"].clone();
            assert_eq!(&listed(), receipt);
            let captured = repository_inventory::capture(&root).unwrap();
            let generation = repository_inventory::generation_for(&captured).unwrap();
            // Simulate exit after registration but before relationship publication.
            assert!(repository_inventory::record(
                &captured,
                repository_inventory::Preparation {
                    status: "complete",
                    source_coverage: "complete",
                    reused: 0,
                    written: 0,
                    unprepared: 0,
                    generation,
                }
            ));
            assert!(listed().is_null());
            repository_inventory::record_relationships(&captured, generation, receipt);
            assert_eq!(&listed(), receipt);
            for i in 0..34 {
                let content = if i == 18 { 17 } else { i };
                std::fs::write(
                    root.join(format!("{i:02}.ts")),
                    format!("export function f{content}() {{ return {content}; }}\n"),
                )
                .unwrap();
            }
            let mut batches = 0;
            let result = prepare(&root, None, |_| {
                batches += 1;
                if batches == 2 {
                    assert_eq!(repository_inventory::reset(&root)["status"], "reset");
                }
            })
            .unwrap();
            assert_eq!(batches, 2, "{result}");
            repository_inventory::record_relationships(&captured, generation, receipt);
            assert!(listed().is_null());
            assert_eq!(result["status"], "partial");
            assert_eq!(result["source_coverage"], "partial");
            assert_eq!(result["inventory"], "unavailable");
            assert_eq!(result["written"], 16);
            assert_eq!(result["reused"], 0);
            assert_eq!(result["unprepared"], 18);
            assert_eq!(result["relationships"]["written"], 0);
            assert_eq!(result["relationships"]["unprepared"], 33);

            let final_root = root.parent().unwrap().join("final");
            std::fs::create_dir(&final_root).unwrap();
            assert_eq!(run(&final_root).unwrap()["inventory"], "recorded");
            for i in 0..20 {
                std::fs::write(
                    final_root.join(format!("{i:02}.ts")),
                    format!("export function final{i}() {{ return {i}; }}\n"),
                )
                .unwrap();
            }
            let mut batches = 0;
            let result = prepare(&final_root, None, |_| {
                batches += 1;
                if batches == 2 {
                    assert_eq!(repository_inventory::reset(&final_root)["status"], "reset");
                }
            })
            .unwrap();
            assert_eq!(batches, 2);
            assert_eq!(
                (result["written"].as_u64(), result["unprepared"].as_u64()),
                (Some(16), Some(4))
            );
            assert_eq!(result["inventory"], "unavailable");

            let sibling = root.parent().unwrap().join("sibling");
            std::fs::create_dir(&sibling).unwrap();
            assert_eq!(run(&sibling).unwrap()["inventory"], "recorded");
            let unchanged = root.parent().unwrap().join("unchanged");
            std::fs::create_dir(&unchanged).unwrap();
            for i in 0..20 {
                std::fs::write(
                    unchanged.join(format!("{i:02}.ts")),
                    format!("export function unchanged{i}() {{ return {i}; }}\n"),
                )
                .unwrap();
            }
            let mut batches = 0;
            let result = prepare(&unchanged, None, |_| {
                batches += 1;
                if batches == 2 {
                    assert_eq!(repository_inventory::reset(&sibling)["status"], "reset");
                }
            })
            .unwrap();
            assert_eq!(batches, 2);
            assert_eq!(
                (result["written"].as_u64(), result["unprepared"].as_u64()),
                (Some(20), Some(0))
            );
            assert_eq!(result["inventory"], "recorded");

            let overflow = root.parent().unwrap().join("overflow");
            std::fs::create_dir(&overflow).unwrap();
            assert_eq!(run(&overflow).unwrap()["inventory"], "recorded");
            for i in 0..8 {
                let mut source = String::new();
                for j in 0..1000 {
                    source.push_str(&format!("export function large_{i}_{j}_abcdefghijklmnopqrstuvwxyz() {{ return {j}; }}\n"));
                }
                std::fs::write(overflow.join(format!("{i:02}.ts")), source).unwrap();
            }
            let mut saw_overflow = false;
            let result = prepare(&overflow, None, |is_overflow| {
                saw_overflow = is_overflow;
                assert_eq!(repository_inventory::reset(&overflow)["status"], "reset");
            })
            .unwrap();
            assert!(saw_overflow);
            assert_eq!(result["written"], 0);
            assert_eq!(result["unprepared"], 8);
            assert_eq!(result["inventory"], "unavailable");

            let unavailable = root.parent().unwrap().join("unavailable");
            std::fs::create_dir(&unavailable).unwrap();
            assert_eq!(run(&unavailable).unwrap()["inventory"], "recorded");
            std::fs::write(
                unavailable.join("item.ts"),
                "export function unavailable() {}\n",
            )
            .unwrap();
            let inventory = root.parent().unwrap().join("cache/inventory-v1.sqlite3");
            let saved = inventory.with_extension("saved");
            let result = prepare(&unavailable, None, |_| {
                std::fs::rename(&inventory, &saved).unwrap();
                std::fs::create_dir(&inventory).unwrap();
            })
            .unwrap();
            std::fs::remove_dir(&inventory).unwrap();
            std::fs::rename(&saved, &inventory).unwrap();
            assert_eq!(result["written"], 1);
            assert_eq!(result["unprepared"], 0);
            assert_eq!(result["inventory"], "unavailable");
        });
    }

    #[test]
    fn superseded_batch_counts_pending_rows_as_unprepared() {
        let mut batch = Batch::default();
        batch
            .rows
            .push(index::PreparedRow::new(blake3::hash(b"one"), &1).unwrap());
        batch.duplicates = 2;
        let mut counts = Counts::default();
        assert!(batch.discard_if_superseded(true, &mut counts));
        assert_eq!(
            (counts.written, counts.reused, counts.unprepared),
            (0, 0, 3)
        );
        assert!(batch.rows.as_slice().is_empty());
    }

    #[test]
    fn preparation_batch_bounds() {
        let mut batch = Batch::default();
        let row = |size: usize| {
            index::PreparedRow::new(blake3::hash(b"row"), &"x".repeat(size - 2)).unwrap()
        };
        assert!(!batch.rows.would_overflow(&row(512 * 1024 + 1)));
        batch.rows.push(row(512 * 1024 - 1));
        assert!(batch.rows.would_overflow(&row(2)));
        assert!(!batch.rows.full());
        batch.rows.clear();
        for _ in 0..16 {
            assert!(!batch.rows.full());
            batch.rows.push(row(2));
        }
        assert!(batch.rows.full());
    }
}

#[cfg(all(test, unix))]
#[test]
fn shared_reference_preparation() {
    use std::fs;
    crate::test_cache::isolated(|home| {
        let a = home.join("a");
        let b = home.join("b");
        for root in [&a, &b] {
            fs::create_dir(root).unwrap();
            fs::write(root.join("base.ts"), "export function alpha() {}").unwrap();
            fs::write(
                root.join("read.ts"),
                "import { alpha } from './base'; alpha();",
            )
            .unwrap();
        }
        let prepare = |root: &Path| run(root).unwrap()["relationships"].clone();
        assert_eq!(prepare(&a)["written"], 2);
        assert_eq!(prepare(&b)["reused"], 2);
        fs::write(
            b.join("read.ts"),
            "import { bravo } from './base'; bravo();",
        )
        .unwrap();
        let delta = prepare(&b);
        assert_eq!(delta["written"], 1);
        assert_eq!(delta["reused"], 1);
        assert_eq!(prepare(&a)["reused"], 2);
        assert_eq!(repository_inventory::reset(&b)["status"], "reset");
        assert_eq!(prepare(&b)["written"], 2);
        assert_eq!(prepare(&a)["reused"], 2);
    });
}
