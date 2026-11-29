//! Disposable derived data. Worktree membership always comes from the live walker.
use crate::declarations::Declarations;
use rusqlite::{Connection, OpenFlags, params};
use std::{env, path::Path, time::Duration};

pub(crate) struct Index {
    db: Connection,
    namespace: blake3::Hasher,
}

impl Index {
    pub(crate) fn open(root: &Path) -> Option<Self> {
        let dir = std::fs::canonicalize(env::var_os("ASTROGRAPH_CACHE_DIR")?).ok()?;
        if !dir.is_dir() || dir.starts_with(root.canonicalize().ok()?) {
            return None;
        }
        let flags = OpenFlags::SQLITE_OPEN_READ_WRITE
            | OpenFlags::SQLITE_OPEN_CREATE
            | OpenFlags::SQLITE_OPEN_NOFOLLOW;
        let db = Connection::open_with_flags(dir.join("declarations-v1.sqlite3"), flags).ok()?;
        db.busy_timeout(Duration::ZERO).ok()?;
        db.execute_batch(
            "CREATE TABLE IF NOT EXISTS declarations
             (key BLOB PRIMARY KEY, payload BLOB NOT NULL, checksum BLOB NOT NULL) WITHOUT ROWID;",
        )
        .ok()?;
        let mut namespace = blake3::Hasher::new();
        namespace.update(b"astrograph/declarations/v1");
        // Dependency and extractor changes independently invalidate derived spans.
        namespace.update(blake3::hash(include_bytes!("../Cargo.lock")).as_bytes());
        namespace.update(blake3::hash(include_bytes!("declarations.rs")).as_bytes());
        Some(Self { db, namespace })
    }

    pub(crate) fn key(&self, tsx: bool, source: &str) -> blake3::Hash {
        let mut hash = self.namespace.clone();
        hash.update(&[u8::from(tsx)]);
        hash.update(source.as_bytes());
        hash.finalize()
    }

    pub(crate) fn read(&self, key: &blake3::Hash) -> Option<Declarations> {
        let (payload, sum): (Vec<u8>, Vec<u8>) = self.db.query_row(
            "SELECT payload, checksum FROM declarations WHERE key=? AND length(payload)<=16777216",
            [key.as_bytes().as_slice()], |row| Ok((row.get(0)?, row.get(1)?)),
        ).ok()?;
        if sum != blake3::keyed_hash(key.as_bytes(), &payload).as_bytes() {
            return None;
        }
        serde_json::from_slice(&payload).ok()
    }

    pub(crate) fn write(&self, key: &blake3::Hash, records: &Declarations) {
        let Ok(payload) = serde_json::to_vec(records) else {
            return;
        };
        let checksum = blake3::keyed_hash(key.as_bytes(), &payload);
        let _ = self.db.execute(
            "INSERT OR REPLACE INTO declarations(key,payload,checksum) VALUES(?,?,?)",
            params![
                key.as_bytes().as_slice(),
                payload,
                checksum.as_bytes().as_slice()
            ],
        );
    }
}
