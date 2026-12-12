use crate::index;
use rusqlite::params;
use serde_json::{Value, json};
use std::fs;
#[cfg(unix)]
use std::os::unix::fs::MetadataExt;
use std::path::Path;

pub(crate) const MAX_ROOTS: usize = 100;

#[derive(Clone, Copy)]
pub(crate) struct Preparation {
    pub status: &'static str,
    pub source_coverage: &'static str,
    pub reused: usize,
    pub written: usize,
    pub unprepared: usize,
}

fn metadata_identity(metadata: &fs::Metadata) -> Option<String> {
    #[cfg(unix)]
    {
        Some(format!("{}:{}", metadata.dev(), metadata.ino()))
    }
    #[cfg(not(unix))]
    {
        Some(format!("{:?}", metadata.created().ok()?))
    }
}

#[derive(PartialEq, Eq)]
pub(crate) struct PreparedRoot {
    root: String,
    identity: String,
}

pub(crate) fn capture(path: &Path) -> Option<PreparedRoot> {
    let path = path.canonicalize().ok()?;
    let metadata = fs::metadata(&path).ok()?;
    if !metadata.is_dir() {
        return None;
    }
    let root = path.to_str()?.to_owned();
    let mut identity = metadata_identity(&metadata)?;
    match fs::metadata(path.join(".git")) {
        Ok(git) => {
            identity.push(':');
            identity.push_str(&metadata_identity(&git)?);
        }
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => (),
        Err(_) => return None,
    }
    Some(PreparedRoot { root, identity })
}

pub(crate) fn record(captured: &PreparedRoot, preparation: Preparation) -> bool {
    let root = Path::new(&captured.root);
    if capture(root).as_ref() != Some(captured) {
        return false;
    }
    // Persist the original identity even when the path changes after this
    // check. A subsequent listing will then mark the old preparation unavailable.
    let Some(db) = index::open_inventory(root, true) else {
        return false;
    };
    db.execute(
        "INSERT OR REPLACE INTO prepared_roots
         (root, identity, status, source_coverage, reused, written, unprepared)
         VALUES (?, ?, ?, ?, ?, ?, ?)",
        params![
            captured.root,
            captured.identity,
            preparation.status,
            preparation.source_coverage,
            preparation.reused as i64,
            preparation.written as i64,
            preparation.unprepared as i64,
        ],
    )
    .is_ok()
}

pub(crate) fn list(root_for_cache: &Path) -> Value {
    if !index::enabled() {
        return json!({"status":"unavailable","reason":"cache disabled","roots":[],"omitted_at_least":0});
    }
    let Some(db) = index::open_inventory(root_for_cache, false) else {
        return json!({"status":"unavailable","reason":"cache storage unavailable","roots":[],"omitted_at_least":0});
    };
    let mut statement = match db.prepare(
        "SELECT root, identity, status, source_coverage, reused, written, unprepared
         FROM prepared_roots ORDER BY root LIMIT ?",
    ) {
        Ok(statement) => statement,
        Err(_) => {
            return json!({"status":"unavailable","reason":"cache storage unavailable","roots":[],"omitted_at_least":0});
        }
    };
    let rows = statement
        .query_map([MAX_ROOTS as i64 + 1], |row| {
            Ok((
                row.get::<_, String>(0)?,
                row.get::<_, String>(1)?,
                row.get::<_, String>(2)?,
                row.get::<_, String>(3)?,
                row.get::<_, i64>(4)?,
                row.get::<_, i64>(5)?,
                row.get::<_, i64>(6)?,
            ))
        })
        .ok();
    let Some(rows) = rows else {
        return json!({"status":"unavailable","reason":"cache storage unavailable","roots":[],"omitted_at_least":0});
    };
    let mut roots = Vec::new();
    let mut total = 0usize;
    for row in rows {
        let Ok(row) = row else {
            return json!({"status":"unavailable","reason":"cache storage unavailable","roots":[],"omitted_at_least":0});
        };
        total += 1;
        if roots.len() >= MAX_ROOTS {
            continue;
        }
        let (root, stored_identity, recorded_status, coverage, reused, written, unprepared) = row;
        let available = capture(Path::new(&root))
            .is_some_and(|current| current.root == root && current.identity == stored_identity);
        roots.push(json!({
            "root": root,
            "status": if available { recorded_status } else { "unavailable".to_owned() },
            "source_coverage": if available { coverage.as_str() } else { "partial" },
            "selectable": available,
            "reused": reused,
            "written": written,
            "unprepared": unprepared,
        }));
    }
    let omitted = total.saturating_sub(roots.len());
    json!({"status":if omitted == 0 {"complete"} else {"partial"},"roots":roots,"omitted_at_least":omitted})
}

#[cfg(all(test, unix))]
mod tests {
    use super::*;

    #[test]
    fn registration_rejects_replacement_after_capture() -> std::io::Result<()> {
        let temp =
            std::env::temp_dir().join(format!("astrograph-inventory-swap-{}", std::process::id()));
        fs::create_dir(&temp)?;
        let root = temp.join("checkout");
        fs::create_dir(&root)?;
        let captured = capture(&root).expect("capture original directory");
        fs::rename(&root, temp.join("original"))?;
        fs::create_dir(&root)?;
        let recorded = record(
            &captured,
            Preparation {
                status: "complete",
                source_coverage: "complete",
                reused: 0,
                written: 1,
                unprepared: 0,
            },
        );
        fs::remove_dir_all(&temp)?;
        assert!(!recorded);
        Ok(())
    }
}
