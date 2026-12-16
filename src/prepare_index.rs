use crate::{declarations, index, repository_inventory, search, walker};
use serde_json::json;
use std::path::Path;

const MAX_PAYLOAD: usize = 512 * 1024;
const MAX_ENTRIES: usize = 4096;
const MAX_BYTES: usize = 8 * 1024 * 1024;

pub(crate) fn run(root: &Path) -> Result<serde_json::Value, String> {
    if !index::enabled() {
        return Ok(
            json!({"status":"unavailable","source_coverage":"partial","reason":"cache disabled","reused":0,"written":0,"unprepared":0}),
        );
    }
    let Some(_coordination) = index::declaration_writer(root, std::time::Duration::from_secs(3))
    else {
        return Ok(
            json!({"status":"unavailable","source_coverage":"partial","reason":"preparation coordination unavailable","reused":0,"written":0,"unprepared":0}),
        );
    };
    let setup = || {
        let captured = repository_inventory::capture(root);
        let generation = match &captured {
            Some(captured) => repository_inventory::generation_for(captured),
            None => repository_inventory::generation(root),
        }?;
        let db = index::Index::declarations(root, true, generation)?;
        Some((captured, generation, db))
    };
    let Some((captured, generation, mut db)) = setup() else {
        return Ok(
            json!({"status":"unavailable","source_coverage":"partial","reason":"checkout or cache scope unavailable","reused":0,"written":0,"unprepared":0}),
        );
    };
    let (paths, mut partial) = walker::discover_bounded(root, MAX_ENTRIES)
        .map_err(|error| format!("preparing declaration index: {error}"))?;
    let mut bytes = 0;
    let mut counts = Counts::default();
    let mut batch = Batch::default();
    for path in paths {
        let Some(syntax) = declarations::declaration_source_type(&path) else {
            continue;
        };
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
        if batch.rows.iter().any(|row| row.key == key) {
            batch.duplicates += 1;
            continue;
        }
        match db.stage_declaration(&source, syntax) {
            Ok(None) => counts.reused += 1,
            Ok(Some(row)) => {
                if batch.would_overflow(row.len()) {
                    batch.flush(&db, &mut counts);
                }
                batch.bytes += row.len();
                batch.rows.push(row);
                if batch.full() {
                    batch.flush(&db, &mut counts);
                }
            }
            Err(()) => counts.unprepared += 1,
        }
    }
    batch.flush(&db, &mut counts);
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
    let registered = captured
        .as_ref()
        .is_some_and(|root| repository_inventory::record(root, preparation));
    Ok(json!({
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
    rows: Vec<index::PreparedRow>,
    bytes: usize,
    duplicates: usize,
    // Shared across flushes for this preparation only.
    slept_ms: u64,
}

impl Batch {
    fn would_overflow(&self, next: usize) -> bool {
        !self.rows.is_empty() && self.bytes + next > MAX_PAYLOAD
    }

    fn full(&self) -> bool {
        self.rows.len() >= 16 || self.bytes >= MAX_PAYLOAD
    }

    fn flush(&mut self, db: &index::Index, counts: &mut Counts) {
        if self.rows.is_empty() {
            return;
        }
        if db.write_preparation_batch(&self.rows, &mut self.slept_ms) {
            counts.written += self.rows.len();
            counts.reused += self.duplicates;
        } else {
            counts.unprepared += self.rows.len() + self.duplicates;
        }
        self.rows.clear();
        self.bytes = 0;
        self.duplicates = 0;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn preparation_batch_bounds() {
        let mut batch = Batch::default();
        for n in 0..16 {
            assert!(!batch.full());
            batch
                .rows
                .push(index::PreparedRow::new(blake3::hash(&[n]), &n).unwrap());
        }
        assert!(batch.full());
        batch.rows.truncate(1);
        batch.bytes = MAX_PAYLOAD - 1;
        assert!(!batch.would_overflow(1));
        assert!(batch.would_overflow(2));
        assert!(!batch.full());
        batch.bytes += 1;
        assert!(batch.full());
        batch.bytes += 1;
        assert!(batch.full());
        assert!(!Batch::default().would_overflow(MAX_PAYLOAD + 1));
    }
}
