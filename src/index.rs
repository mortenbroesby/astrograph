//! Disposable derived data. Worktree membership always comes from the live walker.
use rusqlite::{Connection, OpenFlags, params};
use serde::{Serialize, de::DeserializeOwned};
use std::{env, path::Path, time::Duration};

pub(crate) struct Index {
    db: Connection,
    namespace: blake3::Hasher,
    lexical: bool,
}

impl Index {
    pub(crate) fn declarations(root: &Path, write: bool) -> Option<Self> {
        Self::connect(root, false, write)
    }

    pub(crate) fn lexical(root: &Path, write: bool) -> Option<Self> {
        Self::connect(root, true, write)
    }

    fn connect(root: &Path, lexical: bool, write: bool) -> Option<Self> {
        let dir = std::fs::canonicalize(env::var_os("ASTROGRAPH_CACHE_DIR")?).ok()?;
        if !dir.is_dir() || dir.starts_with(root.canonicalize().ok()?) {
            return None;
        }
        let flags = if write {
            OpenFlags::SQLITE_OPEN_READ_WRITE | OpenFlags::SQLITE_OPEN_CREATE
        } else {
            OpenFlags::SQLITE_OPEN_READ_ONLY
        } | OpenFlags::SQLITE_OPEN_NOFOLLOW;
        let file = if lexical {
            "lexical-v1.sqlite3"
        } else {
            "declarations-v1.sqlite3"
        };
        let db = Connection::open_with_flags(dir.join(file), flags).ok()?;
        db.busy_timeout(Duration::ZERO).ok()?;
        if write {
            db.execute_batch(if lexical {
                "CREATE TABLE IF NOT EXISTS passages
                 (key BLOB PRIMARY KEY, payload BLOB NOT NULL, checksum BLOB NOT NULL) WITHOUT ROWID;"
            } else {
                "CREATE TABLE IF NOT EXISTS declarations
                 (key BLOB PRIMARY KEY, payload BLOB NOT NULL, checksum BLOB NOT NULL) WITHOUT ROWID;"
            }).ok()?;
        }
        let mut namespace = blake3::Hasher::new();
        namespace.update(if lexical {
            b"astrograph/lexical/v1"
        } else {
            b"astrograph/declarations/v1"
        });
        namespace.update(blake3::hash(include_bytes!("../Cargo.lock")).as_bytes());
        let extractor: &[u8] = if lexical {
            include_bytes!("search.rs")
        } else {
            include_bytes!("declarations.rs")
        };
        namespace.update(blake3::hash(extractor).as_bytes());
        Some(Self {
            db,
            namespace,
            lexical,
        })
    }

    pub(crate) fn key(&self, tsx: bool, source: &str) -> blake3::Hash {
        let mut hash = self.namespace.clone();
        hash.update(&[u8::from(tsx)]);
        hash.update(source.as_bytes());
        hash.finalize()
    }

    pub(crate) fn read<T: DeserializeOwned>(&self, key: &blake3::Hash) -> Option<T> {
        let (payload, sum): (Vec<u8>, Vec<u8>) = self.db.query_row(
            if self.lexical { "SELECT payload, checksum FROM passages WHERE key=? AND length(payload)<=16777216" } else { "SELECT payload, checksum FROM declarations WHERE key=? AND length(payload)<=16777216" },
            [key.as_bytes().as_slice()], |row| Ok((row.get(0)?, row.get(1)?)),
        ).ok()?;
        if sum != blake3::keyed_hash(key.as_bytes(), &payload).as_bytes() {
            return None;
        }
        serde_json::from_slice(&payload).ok()
    }

    pub(crate) fn write<T: Serialize>(&self, key: &blake3::Hash, records: &T) {
        let Ok(payload) = serde_json::to_vec(records) else {
            return;
        };
        let checksum = blake3::keyed_hash(key.as_bytes(), &payload);
        let _ = self.db.execute(
            if self.lexical {
                "INSERT OR REPLACE INTO passages(key,payload,checksum) VALUES(?,?,?)"
            } else {
                "INSERT OR REPLACE INTO declarations(key,payload,checksum) VALUES(?,?,?)"
            },
            params![
                key.as_bytes().as_slice(),
                payload,
                checksum.as_bytes().as_slice()
            ],
        );
    }
}
