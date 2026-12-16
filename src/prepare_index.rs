use crate::{declarations, index, repository_inventory, search, walker};
use serde_json::json;
use std::path::Path;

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
    let Some((captured, generation, db)) = setup() else {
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
        match declarations::prepare_record(&db, &source, syntax, &batch.rows) {
            declarations::PrepareRecord::Reused => counts.reused += 1,
            declarations::PrepareRecord::Duplicate => batch.duplicates += 1,
            declarations::PrepareRecord::Pending(row) => {
                if should_flush(batch.rows.len(), batch.bytes, row.len()) {
                    batch.flush(&db, &mut counts);
                }
                batch.bytes += row.len();
                batch.rows.push(row);
            }
            declarations::PrepareRecord::Unprepared => counts.unprepared += 1,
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
}

impl Batch {
    fn flush(&mut self, db: &index::Index, counts: &mut Counts) {
        if self.rows.is_empty() {
            return;
        }
        if db.write_preparation_batch(&self.rows) {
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

fn should_flush(count: usize, bytes: usize, next: usize) -> bool {
    count > 0 && (count >= 16 || bytes.saturating_add(next) > 512 * 1024)
}

#[cfg(test)]
mod tests {
    use super::should_flush;

    #[test]
    fn preparation_batch_bounds() {
        assert!(!should_flush(15, 0, 1));
        assert!(should_flush(16, 0, 1));
        assert!(!should_flush(1, 512 * 1024 - 1, 1));
        assert!(should_flush(1, 512 * 1024, 1));
        assert!(!should_flush(0, 0, 512 * 1024 + 1));
        assert!(should_flush(1, 512 * 1024 + 1, 1));
    }
}
