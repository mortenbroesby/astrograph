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
    let mut reused = 0;
    let mut written = 0;
    let mut unprepared = 0;
    for path in paths {
        let Some(syntax) = declarations::declaration_source_type(&path) else {
            continue;
        };
        let Some(source) = search::read_source(root, &path) else {
            partial = true;
            unprepared += 1;
            continue;
        };
        if bytes + source.len() > MAX_BYTES {
            partial = true;
            unprepared += 1;
            continue;
        }
        bytes += source.len();
        match declarations::prepare_record(&db, &source, syntax) {
            declarations::PrepareRecord::Reused => reused += 1,
            declarations::PrepareRecord::Written => written += 1,
            declarations::PrepareRecord::Unprepared => {
                partial = true;
                unprepared += 1;
            }
        }
    }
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
