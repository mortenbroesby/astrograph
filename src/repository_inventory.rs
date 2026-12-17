use crate::{index, response};
use rusqlite::{OptionalExtension, TransactionBehavior, params};
use serde_json::{Value, json};
use std::fs;
#[cfg(unix)]
use std::os::unix::fs::MetadataExt;
use std::path::Path;

const MAX_ROOTS: usize = 100;
const MAX_ROOT_BYTES: usize = 4096;
const DEFAULT_RESULT_BYTES: u32 = 16384;
const MAX_RESULT_BYTES: u32 = 1024 * 1024;

#[derive(Clone, Copy)]
pub(crate) struct Preparation {
    pub status: &'static str,
    pub source_coverage: &'static str,
    pub reused: usize,
    pub written: usize,
    pub unprepared: usize,
    pub generation: Generation,
}

#[derive(Clone, Copy, Default)]
pub(crate) struct Generation {
    sequence: i64,
    pub(crate) namespace: Option<blake3::Hash>,
}

const CREATE_RECEIPTS: &str = "CREATE TABLE IF NOT EXISTS relationship_receipts (
        root TEXT PRIMARY KEY, identity TEXT NOT NULL, receipt TEXT NOT NULL
     ) WITHOUT ROWID";

const CREATE_GENERATIONS: &str = "CREATE TABLE IF NOT EXISTS checkout_generations (
        root TEXT NOT NULL, identity TEXT NOT NULL, sequence INTEGER NOT NULL,
        PRIMARY KEY(root, identity)
     ) WITHOUT ROWID";

pub(crate) fn generation(root: &Path) -> Option<Generation> {
    generation_with_root(root).0
}

pub(crate) fn generation_with_root(root: &Path) -> (Option<Generation>, Option<PreparedRoot>) {
    let generation = |root: &Path| -> Option<(Generation, Option<PreparedRoot>)> {
        let path = root.canonicalize().ok()?;
        let Some(key) = inventory_key(&path) else {
            return Some((Generation::default(), None));
        };
        if let Some(captured) = capture(&path) {
            return generation_for(&captured).map(|generation| (generation, Some(captured)));
        }
        // A readable checkout can lack reliable Git or creation-time metadata.
        // Shared reuse is safe only when this path has no prior scoped reset.
        let Some(db) = index::read_checkout_inventory(&path).ok()? else {
            return Some((Generation::default(), None));
        };
        let lookup = db.query_row(
            "SELECT EXISTS(SELECT 1 FROM checkout_generations WHERE root = ?)",
            [key],
            |row| row.get::<_, bool>(0),
        );
        match lookup {
            Ok(false) => Some((Generation::default(), None)),
            Err(_) if !has_generation_table(&db).ok()? => Some((Generation::default(), None)),
            _ => None,
        }
    };
    match generation(root) {
        Some((generation, captured)) => (Some(generation), captured),
        None => (None, None),
    }
}

fn has_generation_table(db: &rusqlite::Connection) -> rusqlite::Result<bool> {
    db.query_row(
        "SELECT EXISTS(SELECT 1 FROM sqlite_schema WHERE type='table' AND name='checkout_generations')",
        [], |row| row.get(0),
    )
}

fn sequence(db: &rusqlite::Connection, root: &PreparedRoot) -> rusqlite::Result<i64> {
    let value = db
        .query_row(
            "SELECT sequence FROM checkout_generations WHERE root = ? AND identity = ?",
            params![root.root, root.identity],
            |row| row.get::<_, i64>(0),
        )
        .optional();
    match value {
        Ok(value) => Ok(value.unwrap_or(0)),
        Err(_) if !has_generation_table(db)? => Ok(0),
        Err(error) => Err(error),
    }
}

pub(crate) fn generation_for(captured: &PreparedRoot) -> Option<Generation> {
    let Some(db) = index::read_checkout_inventory(Path::new(&captured.root)).ok()? else {
        return Some(Generation::default());
    };
    let sequence = sequence(&db, captured).ok()?;
    if sequence < 0 {
        return None;
    }
    let namespace = (sequence != 0).then(|| {
        let mut hash = blake3::Hasher::new();
        hash.update(b"astrograph/checkout-generation/v1");
        hash.update(&(captured.root.len() as u64).to_le_bytes());
        hash.update(captured.root.as_bytes());
        hash.update(captured.identity.as_bytes());
        hash.update(&sequence.to_le_bytes());
        hash.finalize()
    });
    Some(Generation {
        sequence,
        namespace,
    })
}

pub(crate) fn superseded(captured: &PreparedRoot, original: Generation) -> bool {
    generation_for(captured).is_some_and(|current| current.sequence > original.sequence)
}

fn metadata_identity(metadata: &fs::Metadata) -> Option<String> {
    // Inodes can be reused after deletion. If the filesystem cannot supply
    // creation time, leave the checkout unregistered rather than guess.
    let created = metadata
        .created()
        .ok()?
        .duration_since(std::time::UNIX_EPOCH)
        .ok()?
        .as_nanos();
    #[cfg(unix)]
    {
        Some(format!("{}:{}:{created}", metadata.dev(), metadata.ino()))
    }
    #[cfg(not(unix))]
    {
        Some(created.to_string())
    }
}

#[derive(PartialEq, Eq)]
pub(crate) struct PreparedRoot {
    root: String,
    identity: String,
}

fn inventory_key(path: &Path) -> Option<&str> {
    path.to_str().filter(|root| root.len() <= MAX_ROOT_BYTES)
}

pub(crate) fn capture(path: &Path) -> Option<PreparedRoot> {
    let path = path.canonicalize().ok()?;
    let metadata = fs::metadata(&path).ok()?;
    if !metadata.is_dir() {
        return None;
    }
    let root = inventory_key(&path)?.to_owned();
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
    index::retry_busy(7, &mut 0, 63, || record_once(captured, preparation))
}

fn record_once(captured: &PreparedRoot, preparation: Preparation) -> rusqlite::Result<bool> {
    let root = Path::new(&captured.root);
    if capture(root).as_ref() != Some(captured) {
        return Ok(false);
    }
    // Persist the original identity even when the path changes after this
    // check. A subsequent listing will then mark the old preparation unavailable.
    let Some(mut db) = index::register_inventory(root)? else {
        return Ok(false);
    };
    let tx = db.transaction_with_behavior(TransactionBehavior::Immediate)?;
    if sequence(&tx, captured)? != preparation.generation.sequence
        || capture(root).as_ref() != Some(captured)
    {
        return Ok(false);
    }
    tx.execute_batch(CREATE_RECEIPTS)?;
    tx.execute(
        "DELETE FROM relationship_receipts WHERE root = ?",
        [&captured.root],
    )?;
    tx.execute(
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
    )?;
    tx.commit()?;
    Ok(true)
}

// A typed decode rejects duplicate fields, including conflicting statuses.
#[derive(serde::Deserialize, serde::Serialize)]
#[serde(deny_unknown_fields)]
struct RelationshipReceipt {
    status: String,
    reused: u16,
    written: u16,
    unprepared: u16,
    deferred: bool,
    evicted: bool,
}

impl RelationshipReceipt {
    fn valid(&self) -> bool {
        let total =
            usize::from(self.reused) + usize::from(self.written) + usize::from(self.unprepared);
        total <= crate::prepare_index::MAX_ENTRIES
            && match self.status.as_str() {
                "complete" => self.unprepared == 0,
                "partial" => true,
                "unavailable" => self.reused == 0 && self.written == 0,
                _ => false,
            }
    }
}

pub(crate) fn record_relationships(
    captured: &PreparedRoot,
    generation: Generation,
    receipt: &Value,
) {
    let root = Path::new(&captured.root);
    let Some(mut db) = index::update_inventory(root) else {
        return;
    };
    let Ok(tx) = db.transaction_with_behavior(TransactionBehavior::Immediate) else {
        return;
    };
    if sequence(&tx, captured).ok() != Some(generation.sequence)
        || capture(root).as_ref() != Some(captured)
    {
        return;
    }
    let result = tx.execute(
        "INSERT OR REPLACE INTO relationship_receipts (root, identity, receipt)
         SELECT root, identity, ?3 FROM prepared_roots WHERE root=?1 AND identity=?2",
        params![captured.root, captured.identity, receipt.to_string()],
    );
    if matches!(result, Ok(1)) {
        let _ = tx.commit();
    }
}

impl PreparedRoot {
    pub(crate) fn owner_tag(&self) -> [u8; 32] {
        let mut h = blake3::Hasher::new();
        h.update(self.root.as_bytes());
        h.update(&[0]);
        h.update(self.identity.as_bytes());
        *h.finalize().as_bytes()
    }

    // Serialize the final rename with reset. No parsing or file writes inside the transaction.
    pub(crate) fn publish(
        &self,
        generation: Generation,
        rename: impl FnOnce() -> Option<()>,
    ) -> Option<()> {
        let root = Path::new(&self.root);
        let mut db = index::update_inventory(root)?;
        let tx = db
            .transaction_with_behavior(TransactionBehavior::Immediate)
            .ok()?;
        if sequence(&tx, self).ok()? != generation.sequence || capture(root).as_ref() != Some(self)
        {
            return None;
        }
        rename()?;
        tx.commit().ok()
    }
}
pub(crate) fn reset(root: &Path) -> Value {
    if !index::enabled() {
        return json!({"status":"unavailable","reason":"cache disabled"});
    }
    let Some(captured) = capture(root) else {
        return json!({"status":"unavailable","reason":"checkout unavailable"});
    };
    let Some(mut db) = index::update_inventory(root) else {
        return json!({"status":"unavailable","reason":"cache storage unavailable"});
    };
    let Ok(tx) = db.transaction_with_behavior(TransactionBehavior::Immediate) else {
        return json!({"status":"unavailable","reason":"cache storage unavailable"});
    };
    let current = tx
        .query_row(
            "SELECT identity FROM prepared_roots WHERE root = ?",
            [&captured.root],
            |row| row.get::<_, String>(0),
        )
        .optional();
    let identity = match current {
        Ok(Some(prepared)) => prepared,
        Ok(None) => return json!({"status":"unavailable","reason":"checkout is not prepared"}),
        Err(_) => return json!({"status":"unavailable","reason":"cache storage unavailable"}),
    };
    if identity != captured.identity {
        return json!({"status":"stale","reason":"checkout identity changed"});
    }
    let Some(next) = sequence(&tx, &captured)
        .ok()
        .filter(|value| *value >= 0)
        .and_then(|value| value.checked_add(1))
    else {
        return json!({"status":"unavailable","reason":"cache generation unavailable"});
    };
    if capture(root).as_ref() != Some(&captured) {
        return json!({"status":"stale","reason":"checkout identity changed"});
    }
    let reset = || -> rusqlite::Result<usize> {
        tx.execute_batch(CREATE_GENERATIONS)?;
        tx.execute_batch(CREATE_RECEIPTS)?;
        tx.execute(
            "DELETE FROM relationship_receipts WHERE root = ?",
            [&captured.root],
        )?;
        tx.execute(
            "INSERT INTO checkout_generations (root, identity, sequence) VALUES (?, ?, ?)
             ON CONFLICT(root, identity) DO UPDATE SET sequence=excluded.sequence",
            params![captured.root, captured.identity, next],
        )?;
        tx.execute(
            "UPDATE prepared_roots SET status='partial', source_coverage='partial',
             reused=0, written=0, unprepared=0 WHERE root=? AND identity=?",
            params![captured.root, captured.identity],
        )
    };
    if !matches!(reset(), Ok(1)) || tx.commit().is_err() {
        return json!({"status":"unavailable","reason":"cache storage unavailable"});
    }
    json!({"status":"reset","root":captured.root,"generation":next})
}

fn unavailable(reason: &str) -> Value {
    json!({"status":"unavailable","reason":reason,"roots":[],"omitted_at_least":0})
}

fn inventory(roots: Vec<Value>, omitted: usize) -> Value {
    json!({"status":if omitted == 0 {"complete"} else {"partial"},"roots":roots,"omitted_at_least":omitted})
}

pub(crate) fn list(budget: Option<u32>) -> Value {
    if !index::enabled() {
        return unavailable("cache disabled");
    }
    let db = match index::read_inventory() {
        Ok(Some(db)) => db,
        Ok(None) => return inventory(Vec::new(), 0),
        Err(()) => return unavailable("cache storage unavailable"),
    };
    let budget = budget.unwrap_or(DEFAULT_RESULT_BYTES).min(MAX_RESULT_BYTES) as usize;
    let mut statement = match db.prepare(
        "SELECT CASE WHEN length(CAST(root AS BLOB)) <= ?2 THEN root END,
                CASE WHEN length(CAST(identity AS BLOB)) <= 256 THEN identity END,
                CASE WHEN status IN ('complete', 'partial') THEN status END,
                CASE WHEN source_coverage IN ('complete', 'partial') THEN source_coverage END,
                reused, written, unprepared
         FROM prepared_roots ORDER BY root LIMIT ?1",
    ) {
        Ok(statement) => statement,
        Err(_) => return unavailable("cache storage unavailable"),
    };
    let rows = statement
        .query_map([MAX_ROOTS as i64 + 1, MAX_ROOT_BYTES as i64], |row| {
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
        return unavailable("cache storage unavailable");
    };
    // Older inventories can lack receipts. Never create tables while listing.
    let mut receipts = db
        .prepare(
            "SELECT CASE WHEN length(CAST(receipt AS BLOB)) <= 256 THEN receipt END
         FROM relationship_receipts WHERE root=? AND identity=?",
        )
        .ok();
    let mut roots = Vec::new();
    let mut total = 0usize;
    // Reserve room for the longest status and omission count. Each additional
    // row includes its JSON escaping and the separator between rows.
    let mut used =
        inventory(Vec::new(), 0).to_string().len() + (MAX_ROOTS + 1).to_string().len() - 1;
    for row in rows {
        let Ok(row) = row else {
            return unavailable("cache storage unavailable");
        };
        total += 1;
        if total > MAX_ROOTS || total != roots.len() + 1 {
            continue;
        }
        let (root, stored_identity, recorded_status, coverage, reused, written, unprepared) = row;
        let available = capture(Path::new(&root))
            .is_some_and(|current| current.root == root && current.identity == stored_identity);
        let receipt = receipts
            .as_mut()
            .filter(|_| available)
            .and_then(|statement| {
                statement
                    .query_row(params![root, stored_identity], |row| {
                        row.get::<_, String>(0)
                    })
                    .ok()
            })
            // Serde also accepts positional arrays for structs.
            .filter(|raw| raw.trim_start().starts_with('{'))
            .and_then(|raw| serde_json::from_str::<RelationshipReceipt>(&raw).ok())
            .filter(RelationshipReceipt::valid);
        let row = json!({
            "relationships": receipt,
            "root": root,
            "status": if available { recorded_status } else { "unavailable".to_owned() },
            "source_coverage": if available { coverage.as_str() } else { "partial" },
            "selectable": available,
            "reused": reused,
            "written": written,
            "unprepared": unprepared,
        });
        let bytes = response::outline_row_bytes(&row, false) + usize::from(!roots.is_empty());
        if used + bytes <= budget {
            used += bytes;
            roots.push(row);
        }
    }
    let omitted = total - roots.len();
    inventory(roots, omitted)
}

#[cfg(all(test, unix))]
mod tests {
    use super::*;

    #[test]
    fn unix_identity_includes_creation_time() -> std::io::Result<()> {
        let metadata = fs::metadata(std::env::temp_dir())?;
        let created = metadata
            .created()?
            .duration_since(std::time::UNIX_EPOCH)
            .expect("temporary directory was created after the Unix epoch");
        assert_eq!(
            metadata_identity(&metadata),
            Some(format!(
                "{}:{}:{}",
                metadata.dev(),
                metadata.ino(),
                created.as_nanos()
            ))
        );
        Ok(())
    }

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
                generation: Generation::default(),
            },
        );
        fs::remove_dir_all(&temp)?;
        assert!(!recorded);
        Ok(())
    }
}
