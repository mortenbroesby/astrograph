//! Disposable derived data. Worktree membership always comes from the live walker.
use crate::repository_inventory::Generation;
use rusqlite::{Connection, OpenFlags, params};
use serde::{Serialize, de::DeserializeOwned};
#[cfg(unix)]
use std::os::unix::fs::{DirBuilderExt, MetadataExt};
use std::{
    env, fs,
    path::{Component, Path, PathBuf},
    time::Duration,
};

pub(crate) fn enabled() -> bool {
    env::var_os("ASTROGRAPH_NO_CACHE").as_deref() != Some(std::ffi::OsStr::new("1"))
}

#[cfg(unix)]
fn default_directory() -> Option<PathBuf> {
    #[cfg(target_os = "macos")]
    let base = PathBuf::from(env::var_os("HOME")?).join("Library/Caches");
    #[cfg(not(target_os = "macos"))]
    let base = env::var_os("XDG_CACHE_HOME")
        .map(PathBuf::from)
        .filter(|path| path.is_absolute())
        .or_else(|| Some(PathBuf::from(env::var_os("HOME")?).join(".cache")))?;
    Some(base.join("astrograph"))
}

#[cfg(not(unix))]
fn default_directory() -> Option<PathBuf> {
    None
}

fn configured_cache_directory() -> Option<PathBuf> {
    let path = env::var_os("ASTROGRAPH_CACHE_DIR")
        .map(PathBuf::from)
        .or_else(default_directory)?;
    (path.is_absolute() && !path.components().any(|c| c == Component::ParentDir)).then_some(path)
}

pub(crate) fn cache_directory(root: Option<&Path>, write: bool) -> Option<PathBuf> {
    if !enabled() {
        return None;
    }
    let directory = configured_cache_directory()?;
    let root = match root {
        Some(root) => Some(root.canonicalize().ok()?),
        None => None,
    };
    let inside_checkout = |path: &Path| root.as_ref().is_some_and(|root| path.starts_with(root));
    if inside_checkout(&directory) {
        return None;
    }
    // Resolve existing ancestors before creating a missing directory. A symlink
    // in the configured cache base may resolve into the selected checkout.
    let mut ancestor = directory.as_path();
    let mut missing = Vec::new();
    while ancestor.symlink_metadata().is_err() {
        if !write {
            return None;
        }
        missing.push(ancestor.file_name()?);
        ancestor = ancestor.parent()?;
    }
    let mut resolved = ancestor.canonicalize().ok()?;
    if !resolved.is_dir() || inside_checkout(&resolved) {
        return None;
    }
    for name in missing.into_iter().rev() {
        resolved.push(name);
        if inside_checkout(&resolved) {
            return None;
        }
        #[cfg(unix)]
        let created = fs::DirBuilder::new().mode(0o700).create(&resolved);
        #[cfg(not(unix))]
        let created = fs::create_dir(&resolved);
        if let Err(error) = created
            && error.kind() != std::io::ErrorKind::AlreadyExists
        {
            return None;
        }
        // Require the newly observed component to be a directory, including
        // when another process created it first.
        if !resolved.symlink_metadata().ok()?.is_dir() {
            return None;
        }
    }
    #[cfg(unix)]
    if env::var_os("ASTROGRAPH_CACHE_DIR").is_none() {
        let leaf = resolved.symlink_metadata().ok()?;
        // SAFETY: geteuid takes no arguments and reads the process credentials.
        let uid = unsafe { libc::geteuid() };
        if !leaf.is_dir() || leaf.uid() != uid || leaf.mode() & 0o077 != 0 {
            return None;
        }
    }
    Some(resolved)
}

// Keep the descriptor open through publication. Never unlink the lock file:
// another process may already be waiting on the same inode.
pub(crate) fn declaration_writer(root: &Path, wait: Duration) -> Option<fs::File> {
    let dir = cache_directory(Some(root), true)?;
    writer_lock(&dir, "prepare.lock", wait)
}

fn writer_lock(dir: &Path, name: &str, wait: Duration) -> Option<fs::File> {
    let mut options = fs::OpenOptions::new();
    options.write(true).create(true).truncate(false);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        // A FIFO can block open itself, before we get to the lock deadline.
        options
            .mode(0o600)
            .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK);
    }
    let file = options.open(dir.join(name)).ok()?;
    if !file.metadata().ok()?.is_file() {
        return None;
    }
    let start = std::time::Instant::now();
    loop {
        match file.try_lock() {
            Ok(()) => return Some(file),
            Err(fs::TryLockError::WouldBlock) => {
                let left = wait.checked_sub(start.elapsed())?;
                std::thread::sleep(left.min(Duration::from_millis(20)));
            }
            Err(fs::TryLockError::Error(_)) => return None,
        }
    }
}

const INVENTORY_FILE: &str = "inventory-v1.sqlite3";

pub(crate) fn register_inventory(root: &Path) -> rusqlite::Result<Option<Connection>> {
    let Some(dir) = cache_directory(Some(root), true) else {
        return Ok(None);
    };
    let flags = OpenFlags::SQLITE_OPEN_READ_WRITE | OpenFlags::SQLITE_OPEN_CREATE;
    let db = open_inventory_at(&dir, flags)?;
    db.execute_batch(
        "CREATE TABLE IF NOT EXISTS prepared_roots
         (root TEXT PRIMARY KEY, identity TEXT NOT NULL, status TEXT NOT NULL,
          source_coverage TEXT NOT NULL, reused INTEGER NOT NULL,
          written INTEGER NOT NULL, unprepared INTEGER NOT NULL) WITHOUT ROWID;",
    )?;
    Ok(Some(db))
}

pub(crate) fn read_inventory() -> Result<Option<Connection>, ()> {
    // Listing a user's inventory is independent of the current source checkout.
    read_inventory_at(&cache_directory(None, false).ok_or(())?)
}

pub(crate) fn read_checkout_inventory(root: &Path) -> Result<Option<Connection>, ()> {
    if !enabled() {
        return Err(());
    }
    if let Some(dir) = cache_directory(Some(root), false) {
        return read_inventory_at(&dir);
    }
    // A genuinely absent cache permits the normal lazy first-write path.
    // An existing but inaccessible or invalid cache cannot establish a scope.
    match configured_cache_directory().ok_or(())?.symlink_metadata() {
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => Ok(None),
        _ => Err(()),
    }
}

pub(crate) fn update_inventory(root: &Path) -> Option<Connection> {
    let dir = cache_directory(Some(root), false)?;
    open_inventory_at(&dir, OpenFlags::SQLITE_OPEN_READ_WRITE).ok()
}

fn read_inventory_at(dir: &Path) -> Result<Option<Connection>, ()> {
    let path = dir.join(INVENTORY_FILE);
    match path.symlink_metadata() {
        Err(error) if error.kind() == std::io::ErrorKind::NotFound => return Ok(None),
        Ok(metadata) if metadata.is_file() => (),
        _ => return Err(()),
    }
    open_inventory_at(dir, OpenFlags::SQLITE_OPEN_READ_ONLY)
        .map(Some)
        .map_err(|_| ())
}

fn open_inventory_at(dir: &Path, flags: OpenFlags) -> rusqlite::Result<Connection> {
    let db = Connection::open_with_flags(
        dir.join(INVENTORY_FILE),
        flags | OpenFlags::SQLITE_OPEN_NOFOLLOW,
    )?;
    db.busy_timeout(Duration::ZERO)?;
    Ok(db)
}

pub(crate) struct PreparedRow {
    pub(crate) key: blake3::Hash,
    payload: Vec<u8>,
    checksum: blake3::Hash,
}

impl PreparedRow {
    pub(crate) fn new<T: Serialize>(key: blake3::Hash, records: &T) -> Option<Self> {
        let payload = serde_json::to_vec(records).ok()?;
        let checksum = blake3::keyed_hash(key.as_bytes(), &payload);
        Some(Self {
            key,
            payload,
            checksum,
        })
    }

    pub(crate) fn len(&self) -> usize {
        self.payload.len()
    }
}

#[derive(Default)]
pub(crate) struct PreparedRows {
    rows: Vec<PreparedRow>,
    bytes: usize,
}

impl PreparedRows {
    const MAX_PAYLOAD: usize = 512 * 1024;

    pub(crate) fn as_slice(&self) -> &[PreparedRow] {
        &self.rows
    }

    pub(crate) fn would_overflow(&self, row: &PreparedRow) -> bool {
        !self.rows.is_empty() && self.bytes + row.len() > Self::MAX_PAYLOAD
    }

    pub(crate) fn push(&mut self, row: PreparedRow) {
        self.bytes += row.len();
        self.rows.push(row);
    }

    pub(crate) fn full(&self) -> bool {
        self.rows.len() >= 16 || self.bytes >= Self::MAX_PAYLOAD
    }

    pub(crate) fn clear(&mut self) {
        self.rows.clear();
        self.bytes = 0;
    }
}

mod retention;
pub(crate) use retention::recycle;

pub(crate) struct Index {
    db: Connection,
    // Declared after db so SQLite closes before the coordination lock is released.
    _writer: Option<fs::File>,
    private: Option<([u8; 64], fs::File)>,
    namespace: blake3::Hasher,
    lexical: bool,
    staged: Option<std::cell::Cell<Option<PreparedRow>>>,
}

impl Index {
    pub(crate) fn declarations(root: &Path, write: bool, generation: Generation) -> Option<Self> {
        Self::connect(root, false, write, generation)
    }

    pub(crate) fn lexical(root: &Path, write: bool, generation: Generation) -> Option<Self> {
        Self::connect(root, true, write, generation)
    }

    fn connect(root: &Path, lexical: bool, write: bool, generation: Generation) -> Option<Self> {
        let dir = cache_directory(Some(root), write)?;
        let private = if let Some(tag) = generation.private {
            let guard = retention::pin(&dir, write)?;
            guard.try_lock_shared().ok()?;
            Some((tag, guard))
        } else {
            None
        };
        let writer = if lexical && write {
            // Refuse aliases of prepare.lock or other files without interfering
            // with their owners. Recheck the opened descriptor after creation.
            #[cfg(unix)]
            if dir
                .join("lexical.lock")
                .symlink_metadata()
                .is_ok_and(|m| m.nlink() != 1)
            {
                return None;
            }
            let file = writer_lock(&dir, "lexical.lock", Duration::ZERO)?;
            #[cfg(unix)]
            if file.metadata().ok()?.nlink() != 1 {
                return None;
            }
            Some(file)
        } else {
            None
        };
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
            b"astrograph/declarations/v2"
        });
        namespace.update(blake3::hash(include_bytes!("../Cargo.lock")).as_bytes());
        let extractor: &[u8] = if lexical {
            include_bytes!("search.rs")
        } else {
            include_bytes!("declarations.rs")
        };
        namespace.update(blake3::hash(extractor).as_bytes());
        if !lexical {
            crate::declarations::include_cache_inputs(&mut namespace);
        }
        if let Some(scope) = generation.namespace {
            namespace.update(scope.as_bytes());
        }
        Some(Self {
            db,
            _writer: writer,
            private,
            namespace,
            lexical,
            staged: None,
        })
    }

    pub(crate) fn key(&self, source: &str) -> blake3::Hash {
        let mut hash = self.namespace.clone();
        hash.update(source.as_bytes());
        hash.finalize()
    }

    pub(crate) fn declaration_key(
        &self,
        syntax: crate::declarations::Dialect,
        source: &str,
    ) -> blake3::Hash {
        let mut hash = self.namespace.clone();
        hash.update(&syntax.key_bytes());
        crate::declarations::include_dialect_cache_inputs(&mut hash, syntax);
        hash.update(source.as_bytes());
        hash.finalize()
    }

    fn storage_key<'a>(&self, key: &'a blake3::Hash) -> std::borrow::Cow<'a, [u8]> {
        match &self.private {
            Some((tag, _)) => [tag.as_slice(), key.as_bytes().as_slice()].concat().into(),
            None => key.as_bytes().as_slice().into(),
        }
    }

    pub(crate) fn read<T: DeserializeOwned>(&self, key: &blake3::Hash) -> Option<T> {
        let (payload, sum): (Vec<u8>, Vec<u8>) = self.db.query_row(
            if self.lexical { "SELECT payload, checksum FROM passages WHERE key=? AND length(payload)<=16777216" } else { "SELECT payload, checksum FROM declarations WHERE key=? AND length(payload)<=16777216" },
            [self.storage_key(key).as_ref()], |row| Ok((row.get(0)?, row.get(1)?)),
        ).ok()?;
        if sum != blake3::keyed_hash(key.as_bytes(), &payload).as_bytes() {
            return None;
        }
        serde_json::from_slice(&payload).ok()
    }

    pub(crate) fn write_preparation_batch(&self, rows: &[PreparedRow], sleep_ms: &mut u64) -> bool {
        self.write_batch(rows, sleep_ms, 32, 512, false)
    }

    pub(crate) fn write_warmup_batch(&self, rows: &[PreparedRow], sleep_ms: &mut u64) -> bool {
        self.write_batch(rows, sleep_ms, 1, 8, true)
    }

    fn write_batch(
        &self,
        rows: &[PreparedRow],
        sleep_ms: &mut u64,
        retries: u32,
        limit: u64,
        yield_when_exhausted: bool,
    ) -> bool {
        retry_busy_policy(retries, sleep_ms, limit, yield_when_exhausted, || {
            let Ok(tx) = self.db.unchecked_transaction() else {
                return Ok(false);
            };
            if !rows.iter().all(|row| self.insert(&tx, row)) {
                return Ok(false);
            }
            // Only a busy commit is retryable. Drop rolls back before we wait.
            match tx.commit() {
                Ok(()) => Ok(true),
                Err(error) if self.db.is_autocommit() => Err(error),
                Err(_) => Ok(false),
            }
        })
    }

    pub(crate) fn write<T: Serialize>(&self, key: &blake3::Hash, records: &T) {
        self.write_checked(key, records);
    }

    pub(crate) fn write_checked<T: Serialize>(&self, key: &blake3::Hash, records: &T) -> bool {
        let Some(row) = PreparedRow::new(*key, records) else {
            return false;
        };
        if let Some(slot) = &self.staged {
            slot.set(Some(row));
            return true;
        }
        self.insert(&self.db, &row)
    }

    // The extractor is part of the cache fingerprint. Capture its single write
    // for the batch without changing extraction or opening a transaction here.
    pub(crate) fn stage_declaration(
        &mut self,
        source: &str,
        syntax: crate::declarations::Dialect,
        observe: impl FnOnce(&tree_sitter::Tree),
    ) -> Result<Option<PreparedRow>, ()> {
        use crate::declarations::{PrepareRecord, prepare_record};
        self.staged = Some(std::cell::Cell::new(None));
        let result = prepare_record(self, source, syntax, observe);
        let row = self.staged.take().and_then(std::cell::Cell::into_inner);
        match (result, row) {
            (PrepareRecord::Written, Some(row)) => Ok(Some(row)),
            (PrepareRecord::Reused, None) => Ok(None),
            _ => Err(()),
        }
    }

    pub(crate) fn stage_warmup(
        &mut self,
        source: &str,
        syntax: crate::declarations::Dialect,
    ) -> Option<PreparedRow> {
        self.staged = Some(std::cell::Cell::new(None));
        crate::declarations::populate(self, source, syntax);
        self.staged.take().and_then(std::cell::Cell::into_inner)
    }

    fn insert(&self, db: &Connection, row: &PreparedRow) -> bool {
        db.execute(
            if self.lexical {
                "INSERT OR REPLACE INTO passages(key,payload,checksum) VALUES(?,?,?)"
            } else {
                "INSERT OR REPLACE INTO declarations(key,payload,checksum) VALUES(?,?,?)"
            },
            params![
                self.storage_key(&row.key).as_ref(),
                row.payload,
                row.checksum.as_bytes().as_slice()
            ],
        )
        .is_ok_and(|rows| rows == 1)
    }
}

// The operation owns its transaction, so it ends before any retry pause.
pub(crate) fn retry_busy(
    retries: u32,
    slept_ms: &mut u64,
    limit_ms: u64,
    operation: impl FnMut() -> rusqlite::Result<bool>,
) -> bool {
    retry_busy_policy(retries, slept_ms, limit_ms, false, operation)
}

fn retry_busy_policy(
    retries: u32,
    slept_ms: &mut u64,
    limit_ms: u64,
    yield_when_exhausted: bool,
    mut operation: impl FnMut() -> rusqlite::Result<bool>,
) -> bool {
    for attempt in 0..=retries {
        match operation() {
            Ok(done) => return done,
            Err(error)
                if error.sqlite_error_code() == Some(rusqlite::ErrorCode::DatabaseBusy)
                    && attempt < retries
                    && (*slept_ms < limit_ms || yield_when_exhausted) =>
            {
                let pause = (1 << attempt.min(4)).min(limit_ms.saturating_sub(*slept_ms));
                *slept_ms += pause;
                if pause == 0 {
                    std::thread::yield_now();
                } else {
                    std::thread::sleep(Duration::from_millis(pause));
                }
            }
            Err(_) => return false,
        }
    }
    false
}

#[cfg(test)]
mod preparation_batch_tests {
    use super::*;

    #[test]
    fn prepared_row_bounds_exact_fit_and_overflow() {
        let row =
            |size: usize| PreparedRow::new(blake3::hash(b"row"), &"x".repeat(size - 2)).unwrap();
        let mut rows = PreparedRows::default();
        rows.push(row(512 * 1024 - 2));
        assert!(!rows.would_overflow(&row(2)));
        assert!(rows.would_overflow(&row(3)));
        rows.push(row(2));
        assert!(rows.full());
    }

    #[test]
    fn lexical_process_death_and_private_refill_recover() {
        const MODE: &str = "ASTROGRAPH_TEST_REFILL_MODE";
        if let Some(mode) = env::var_os(MODE) {
            let dir = PathBuf::from(env::var_os("ASTROGRAPH_TEST_REFILL_DIR").unwrap());
            let root = dir.join(env::var_os("ASTROGRAPH_TEST_REFILL_ROOT").unwrap());
            if mode == "setup" {
                let spawn = |mode: &str, root: &str| {
                    std::process::Command::new(env::current_exe().unwrap())
                        .arg("--exact").arg("index::preparation_batch_tests::lexical_process_death_and_private_refill_recover")
                        .env(MODE, mode).env("ASTROGRAPH_TEST_REFILL_ROOT", root)
                        .spawn().unwrap()
                };
                let wait_for = |path: &Path| {
                    let deadline = std::time::Instant::now() + Duration::from_secs(10);
                    while !path.exists() {
                        assert!(
                            std::time::Instant::now() < deadline,
                            "timed out waiting for {}",
                            path.display()
                        );
                        std::thread::sleep(Duration::from_millis(5));
                    }
                };
                for name in ["a", "b"] {
                    let root = dir.join(name);
                    fs::create_dir(&root).unwrap();
                    fs::write(root.join("source.ts"), "export const refillneedle = 42;\n").unwrap();
                    crate::prepare_index::run(&root).unwrap();
                    assert_eq!(crate::repository_inventory::reset(&root)["status"], "reset");
                }
                let a = dir.join("a");
                let b = dir.join("b");
                let ga = crate::repository_inventory::generation(&a).unwrap();
                let gb = crate::repository_inventory::generation(&b).unwrap();
                assert!(
                    ga.namespace.is_some()
                        && gb.namespace.is_some()
                        && ga.namespace != gb.namespace
                );
                let mut holder = spawn("hold", "a");
                wait_for(&dir.join("held"));
                assert!(Index::lexical(&a, true, ga).is_none());
                holder.kill().unwrap();
                holder.wait().unwrap();
                let writer = Index::lexical(&a, true, ga).expect("OS releases killed writer lock");
                drop(writer);

                // A SQLite reader prevents commit even though the lexical lock is free.
                let reader = Connection::open(dir.join("cache/lexical-v1.sqlite3")).unwrap();
                reader
                    .execute_batch("BEGIN; SELECT * FROM passages;")
                    .unwrap();
                let search = |root: &Path| {
                    let mut warmup = crate::search::Warmup::default();
                    let hits = crate::search::search(root, "refillneedle", 10, None, &mut warmup)
                        .unwrap()
                        .hits;
                    assert_eq!(hits.len(), 1);
                    assert!(hits[0].text.contains("refillneedle"));
                    warmup.after_flush(root);
                    warmup.finish();
                };
                search(&a);
                assert_eq!(
                    reader
                        .query_row("SELECT count(*) FROM passages", [], |r| r.get::<_, i64>(0))
                        .unwrap(),
                    0
                );
                reader.execute_batch("ROLLBACK").unwrap();
                drop(reader);
                let source = fs::read_to_string(a.join("source.ts")).unwrap();
                let complete = |root: &Path, generation| {
                    Index::lexical(root, false, generation).is_some_and(|index| {
                        index
                            .read::<serde_json::Value>(&index.key(&source))
                            .is_some()
                    })
                };
                for _ in 0..3 {
                    for name in ["go", "ready-one", "ready-two"] {
                        let _ = fs::remove_file(dir.join(name));
                    }
                    let mut one = spawn("one", "a");
                    let mut two = spawn("two", "b");
                    wait_for(&dir.join("ready-one"));
                    wait_for(&dir.join("ready-two"));
                    fs::write(dir.join("go"), b"go").unwrap();
                    assert!(one.wait().unwrap().success());
                    assert!(two.wait().unwrap().success());
                    if complete(&a, ga) && complete(&b, gb) {
                        break;
                    }
                }
                assert!(
                    complete(&a, ga) && complete(&b, gb),
                    "private scopes did not converge within three rounds"
                );
                return;
            }
            let generation = crate::repository_inventory::generation(&root).unwrap();
            if mode == "hold" {
                let _writer = Index::lexical(&root, true, generation).unwrap();
                fs::write(dir.join("held"), b"ready").unwrap();
                std::thread::sleep(Duration::from_secs(10));
                panic!("writer was not killed before the deadline");
            }
            fs::write(
                dir.join(format!("ready-{}", mode.to_string_lossy())),
                b"ready",
            )
            .unwrap();
            let deadline = std::time::Instant::now() + Duration::from_secs(10);
            while !dir.join("go").exists() {
                assert!(
                    std::time::Instant::now() < deadline,
                    "start barrier timed out"
                );
                std::thread::sleep(Duration::from_millis(5));
            }
            let mut warmup = crate::search::Warmup::default();
            let result =
                crate::search::search(&root, "refillneedle", 10, None, &mut warmup).unwrap();
            assert_eq!(result.hits.len(), 1);
            assert!(result.hits[0].text.contains("refillneedle"));
            warmup.after_flush(&root);
            warmup.finish();
            return;
        }
        let dir =
            env::temp_dir().join(format!("astrograph-refill-recovery-{}", std::process::id()));
        fs::create_dir(&dir).unwrap();
        let dir = dir.canonicalize().unwrap();
        let child = |mode: &str, root: &str| {
            std::process::Command::new(env::current_exe().unwrap())
                .arg("--exact").arg("index::preparation_batch_tests::lexical_process_death_and_private_refill_recover")
                .env(MODE, mode).env("ASTROGRAPH_TEST_REFILL_DIR", &dir)
                .env("ASTROGRAPH_TEST_REFILL_ROOT", root).env("HOME", &dir)
                .env("ASTROGRAPH_NO_CACHE", "0").env("ASTROGRAPH_CACHE_DIR", dir.join("cache"))
                .spawn().unwrap()
        };
        // Isolate environment-dependent setup as well as both writers from the test harness.
        let mut setup = child("setup", "a");
        assert!(setup.wait().unwrap().success());
        fs::remove_dir_all(&dir).unwrap();
    }

    #[test]
    fn lexical_writer_excludes_another_writer_but_not_readers() {
        const CHILD: &str = "ASTROGRAPH_TEST_LEXICAL_LOCK_CHILD";
        if let Some(dir) = std::env::var_os(CHILD) {
            let root = PathBuf::from(dir).join("root");
            fs::create_dir(&root).unwrap();
            crate::prepare_index::run(&root).unwrap();
            let generation = crate::repository_inventory::generation_with_root(&root)
                .0
                .unwrap();
            let cache = cache_directory(Some(&root), true).unwrap();
            let held = writer_lock(&cache, "lexical.lock", Duration::ZERO).unwrap();
            assert!(Index::lexical(&root, true, generation).is_none());
            assert!(!cache.join("lexical-v1.sqlite3").exists());
            drop(held);
            let writer = Index::lexical(&root, true, generation).unwrap();
            assert!(Index::lexical(&root, true, generation).is_none());
            assert!(Index::lexical(&root, false, generation).is_some());
            assert!(declaration_writer(&root, Duration::ZERO).is_some());
            drop(writer);
            assert!(Index::lexical(&root, true, generation).is_some());
            #[cfg(unix)]
            {
                let lock = cache.join("lexical.lock");
                fs::remove_file(&lock).unwrap();
                fs::hard_link(cache.join("prepare.lock"), &lock).unwrap();
                assert!(Index::lexical(&root, true, generation).is_none());
                assert!(declaration_writer(&root, Duration::ZERO).is_some());
                assert!(Index::lexical(&root, false, generation).is_some());
                fs::remove_file(&lock).unwrap();
                std::os::unix::fs::symlink(root.join("missing"), &lock).unwrap();
                assert!(Index::lexical(&root, true, generation).is_none());
                assert!(Index::lexical(&root, false, generation).is_some());
            }
            return;
        }
        let dir =
            std::env::temp_dir().join(format!("astrograph-lexical-lock-{}", std::process::id()));
        fs::create_dir(&dir).unwrap();
        let output = std::process::Command::new(std::env::current_exe().unwrap())
            .arg("--exact")
            .arg("index::preparation_batch_tests::lexical_writer_excludes_another_writer_but_not_readers")
            .env(CHILD, &dir).env("HOME", &dir).env("ASTROGRAPH_NO_CACHE", "0")
            .env("ASTROGRAPH_CACHE_DIR", dir.join("cache")).output().unwrap();
        fs::remove_dir_all(&dir).unwrap();
        assert!(
            output.status.success() && String::from_utf8_lossy(&output.stdout).contains("1 passed"),
            "{}\n{}",
            String::from_utf8_lossy(&output.stdout),
            String::from_utf8_lossy(&output.stderr)
        );
    }

    #[test]
    fn warmup_retries_after_sleep_budget_exhaustion() {
        let mut slept = 8;
        let mut calls = 0;
        assert!(retry_busy_policy(1, &mut slept, 8, true, || {
            calls += 1;
            if calls == 1 {
                Err(rusqlite::Error::SqliteFailure(
                    rusqlite::ffi::Error::new(rusqlite::ffi::SQLITE_BUSY),
                    None,
                ))
            } else {
                Ok(true)
            }
        }));
        assert_eq!((calls, slept), (2, 8));
        for result in [Ok(false), Err(rusqlite::Error::InvalidQuery)] {
            let mut calls = 0;
            assert!(!retry_busy_policy(1, &mut slept, 8, true, || {
                calls += 1;
                match &result {
                    Ok(value) => Ok(*value),
                    Err(_) => Err(rusqlite::Error::InvalidQuery),
                }
            }));
            assert_eq!(calls, 1);
        }
    }

    #[test]
    fn warmup_batch_rollback() {
        let db = Connection::open_in_memory().unwrap();
        db.execute_batch("CREATE TABLE declarations (key BLOB PRIMARY KEY, payload BLOB NOT NULL, checksum BLOB NOT NULL) WITHOUT ROWID;
            CREATE TRIGGER reject_second BEFORE INSERT ON declarations
            WHEN NEW.payload = X'32' BEGIN SELECT RAISE(FAIL, 'reject'); END;").unwrap();
        let index = Index {
            db,
            _writer: None,
            private: None,
            namespace: blake3::Hasher::new(),
            lexical: false,
            staged: None,
        };
        let row = |n| PreparedRow::new(blake3::hash(&[n]), &n).unwrap();
        assert!(!index.write_warmup_batch(&[row(1), row(2)], &mut 0));
        let count: i64 = index
            .db
            .query_row("SELECT count(*) FROM declarations", [], |r| r.get(0))
            .unwrap();
        assert_eq!(count, 0);
    }

    #[test]
    fn warmup_busy_budget_and_recovery() {
        let path = std::env::temp_dir().join(format!(
            "astrograph-warmup-busy-{}.sqlite",
            std::process::id()
        ));
        std::fs::File::create_new(&path).unwrap();
        let db = Connection::open(&path).unwrap();
        db.busy_timeout(Duration::ZERO).unwrap();
        db.execute_batch("CREATE TABLE declarations (key BLOB PRIMARY KEY, payload BLOB NOT NULL, checksum BLOB NOT NULL) WITHOUT ROWID;").unwrap();
        let reader = Connection::open(&path).unwrap();
        reader
            .execute_batch("BEGIN; SELECT * FROM declarations;")
            .unwrap();
        let index = Index {
            db,
            _writer: None,
            private: None,
            namespace: blake3::Hasher::new(),
            lexical: false,
            staged: None,
        };
        let row = || PreparedRow::new(blake3::hash(b"busy"), &1).unwrap();
        let mut slept = 0;
        for expected in 1..=8 {
            assert!(!index.write_warmup_batch(&[row()], &mut slept));
            assert_eq!(slept, expected);
        }
        assert!(!index.write_warmup_batch(&[row()], &mut slept));
        assert_eq!(slept, 8);
        reader.execute_batch("ROLLBACK").unwrap();
        assert_eq!(
            index
                .db
                .query_row("SELECT count(*) FROM declarations", [], |r| r
                    .get::<_, i64>(0))
                .unwrap(),
            0
        );
        assert!(index.write_warmup_batch(&[row()], &mut slept));
        drop(index);
        drop(reader);
        std::fs::remove_file(path).unwrap();
    }

    #[test]
    fn preparation_recovers_only_from_busy() {
        let mut calls = 0;
        let mut slept = 0;
        assert!(retry_busy(7, &mut slept, 63, || {
            calls += 1;
            if calls == 1 {
                Err(rusqlite::Error::SqliteFailure(
                    rusqlite::ffi::Error::new(rusqlite::ffi::SQLITE_BUSY),
                    None,
                ))
            } else {
                Ok(true)
            }
        }));
        assert_eq!((calls, slept), (2, 1));
        assert!(!retry_busy(7, &mut slept, 63, || Err(
            rusqlite::Error::InvalidQuery
        )));
        assert_eq!(slept, 1);
    }

    #[test]
    fn preparation_batch_rollback() {
        let db = Connection::open_in_memory().unwrap();
        db.execute_batch("CREATE TABLE declarations (key BLOB PRIMARY KEY, payload BLOB NOT NULL, checksum BLOB NOT NULL) WITHOUT ROWID;
            CREATE TRIGGER reject_second BEFORE INSERT ON declarations
            WHEN NEW.payload = X'32' BEGIN SELECT RAISE(FAIL, 'reject'); END;").unwrap();
        let index = Index {
            db,
            _writer: None,
            private: None,
            namespace: blake3::Hasher::new(),
            lexical: false,
            staged: None,
        };
        let key = |n: u8| blake3::hash(&[n]);
        let row = |n| PreparedRow::new(key(n), &n).unwrap();
        assert!(index.write_preparation_batch(&[row(0)], &mut 0));
        let mut sleep_ms = 0;
        assert!(!index.write_preparation_batch(&[row(1), row(2)], &mut sleep_ms));
        assert_eq!(sleep_ms, 0);
        let count: i64 = index
            .db
            .query_row("SELECT count(*) FROM declarations", [], |r| r.get(0))
            .unwrap();
        assert_eq!(count, 1);
        assert_eq!(index.read::<u8>(&key(0)), Some(0));
    }

    #[test]
    fn preparation_busy_budget_is_bounded_and_rolls_back() {
        let path = std::env::temp_dir().join(format!(
            "astrograph-busy-bound-{}.sqlite",
            std::process::id()
        ));
        std::fs::File::create_new(&path).unwrap();
        let db = Connection::open(&path).unwrap();
        db.busy_timeout(Duration::ZERO).unwrap();
        db.execute_batch("CREATE TABLE declarations (key BLOB PRIMARY KEY, payload BLOB NOT NULL, checksum BLOB NOT NULL) WITHOUT ROWID;").unwrap();
        let reader = Connection::open(&path).unwrap();
        reader
            .execute_batch("BEGIN; SELECT * FROM declarations;")
            .unwrap();
        let index = Index {
            db,
            _writer: None,
            private: None,
            namespace: blake3::Hasher::new(),
            lexical: false,
            staged: None,
        };
        let row = || PreparedRow::new(blake3::hash(b"busy"), &1).unwrap();
        let mut sleep_ms = 0;
        assert!(!index.write_preparation_batch(&[row()], &mut sleep_ms));
        assert_eq!(sleep_ms, 463);
        assert!(!index.write_preparation_batch(&[row()], &mut sleep_ms));
        assert_eq!(sleep_ms, 512);
        reader.execute_batch("ROLLBACK").unwrap();
        assert_eq!(
            index
                .db
                .query_row("SELECT count(*) FROM declarations", [], |r| r
                    .get::<_, i64>(0))
                .unwrap(),
            0
        );
        assert!(index.write_preparation_batch(&[row()], &mut sleep_ms));
        drop(index);
        drop(reader);
        let _ = std::fs::remove_file(path);
    }
}
