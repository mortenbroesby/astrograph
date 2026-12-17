//! Bounded recycling of superseded private SQLite rows during preparation.
use super::*;

const BATCH_ROWS: usize = 512;
const BATCH_BYTES: usize = 2 * 1024 * 1024;
const STORE_BYTES: usize = 16 * 1024 * 1024;
const MAX_BATCHES: usize = 8;
const ADMISSION: Duration = Duration::from_millis(50);
type Ranges = [([u8; 96], [u8; 96]); 2];

pub(super) fn pin(dir: &Path, create: bool) -> Option<fs::File> {
    let mut options = fs::OpenOptions::new();
    options.read(true).write(create).create(create);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        options
            .mode(0o600)
            .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK);
    }
    let path = dir.join("private.lock");
    #[cfg(unix)]
    if path
        .symlink_metadata()
        .is_ok_and(|m| !m.is_file() || m.nlink() != 1)
    {
        return None;
    }
    let file = options.open(path).ok()?;
    #[cfg(unix)]
    if file.metadata().ok()?.nlink() != 1 {
        return None;
    }
    if !file.metadata().ok()?.is_file() {
        return None;
    }
    Some(file)
}

pub(crate) fn recycle(root: &Path, generation: Generation) -> Option<()> {
    let tag = generation.private?;
    let dir = cache_directory(Some(root), true)?;
    let guard = pin(&dir, true)?;
    guard.try_lock().ok()?;
    if crate::repository_inventory::generation(root)? != generation {
        return None;
    }
    let ranges = ranges(tag);
    let started = std::time::Instant::now();
    for (file, table) in [
        ("declarations-v1.sqlite3", "declarations"),
        ("lexical-v1.sqlite3", "passages"),
    ] {
        if started.elapsed() < ADMISSION {
            // A busy or absent store must not prevent recovery of the other.
            let _ = sweep(&dir.join(file), table, &ranges, started);
        }
    }
    Some(())
}

fn sweep(path: &Path, table: &str, ranges: &Ranges, started: std::time::Instant) -> Option<()> {
    let meta = path.symlink_metadata().ok()?;
    if !meta.is_file() {
        return None;
    }
    #[cfg(unix)]
    if meta.nlink() != 1 {
        return None;
    }
    let mut db = Connection::open_with_flags(
        path,
        OpenFlags::SQLITE_OPEN_READ_WRITE | OpenFlags::SQLITE_OPEN_NOFOLLOW,
    )
    .ok()?;
    db.busy_timeout(Duration::ZERO).ok()?;
    let mut remaining = STORE_BYTES;
    for _ in 0..MAX_BATCHES {
        if remaining == 0 || started.elapsed() >= ADMISSION {
            break;
        }
        let tx = db
            .transaction_with_behavior(rusqlite::TransactionBehavior::Immediate)
            .ok()?;
        let batch = reclaim_batch(&tx, table, ranges, remaining)?;
        tx.commit().ok()?;
        remaining -= batch.bytes;
        if !batch.more {
            break;
        }
    }
    Some(())
}

#[derive(Default)]
struct Batch {
    count: usize,
    bytes: usize,
    more: bool,
}

// Check every key before deleting a contiguous range in the same transaction.
// Short or malformed keys cause rollback. Never materialize the payloads.
fn reclaim_batch(
    tx: &rusqlite::Transaction<'_>,
    table: &str,
    ranges: &Ranges,
    remaining: usize,
) -> Option<Batch> {
    let mut batch = Batch::default();
    let mut select = tx
        .prepare(&format!(
            "SELECT key, CASE WHEN typeof(payload)='blob' THEN length(payload) END
             FROM {table} WHERE key>? AND key<? ORDER BY key LIMIT ?"
        ))
        .ok()?;
    let mut delete = tx
        .prepare(&format!(
            "DELETE FROM {table} WHERE key>? AND key<=? AND length(key)=96"
        ))
        .ok()?;
    for (low, high) in ranges {
        let before = batch.count;
        let mut last = None;
        let mut rows = select
            .query(params![
                low.as_slice(),
                high.as_slice(),
                (BATCH_ROWS - before) as i64
            ])
            .ok()?;
        while let Some(row) = rows.next().ok()? {
            let key: [u8; 96] = row.get(0).ok()?;
            let bytes = usize::try_from(row.get::<_, i64>(1).ok()?).ok()?;
            let total = batch.bytes.checked_add(bytes)?;
            if total > remaining || (batch.count != 0 && total > BATCH_BYTES) {
                batch.more = true;
                break;
            }
            last = Some(key);
            batch.bytes = total;
            batch.count += 1;
            if batch.count == BATCH_ROWS || batch.bytes >= BATCH_BYTES {
                batch.more = true;
                break;
            }
        }
        drop(rows);
        if let Some(key) = last
            && delete
                .execute(params![low.as_slice(), key.as_slice()])
                .ok()?
                != batch.count - before
        {
            return None;
        }
        if batch.more {
            break;
        }
    }
    (batch.count > 0).then_some(batch)
}

fn ranges(tag: [u8; 64]) -> Ranges {
    // Physical keys are owner | private generation | content key. The two
    // disjoint ranges avoid visiting current records and other checkouts.
    let mut start = [0; 96];
    start[..32].copy_from_slice(&tag[..32]);
    let mut end = [255; 96];
    end[..32].copy_from_slice(&tag[..32]);
    let mut current_start = [0; 96];
    current_start[..64].copy_from_slice(&tag);
    let mut current_end = [255; 96];
    current_end[..64].copy_from_slice(&tag);
    [(start, current_start), (current_end, end)]
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::{
        prepare_index::run,
        repository_inventory::{generation, reset},
    };
    use std::process::Command;

    const CHILD: &str = "ASTROGRAPH_RECLAIM_TEST";
    fn child(dir: &Path, mode: &str) -> Command {
        let mut cmd = Command::new(env::current_exe().unwrap());
        cmd.args([
            "--exact",
            "index::retention::tests::private_reset_recovery",
            "--nocapture",
        ])
        .env(CHILD, mode)
        .env("HOME", dir)
        .env("ASTROGRAPH_CACHE_DIR", dir.join("cache"))
        .env(
            "ASTROGRAPH_NO_CACHE",
            if mode == "disabled" { "1" } else { "0" },
        );
        cmd
    }

    fn prepare(root: &Path) {
        assert_eq!(run(root).unwrap()["inventory"], "recorded");
        let mut warm = crate::search::Warmup::default();
        let reply = crate::search::search(root, "samplevalue", 10, None, &mut warm).unwrap();
        assert!(reply.hits[0].text.contains("samplevalue"));
        warm.after_flush(root);
        warm.finish();
    }

    fn keys(cache: &Path) -> [std::collections::BTreeSet<Vec<u8>>; 2] {
        [("declarations", "declarations"), ("lexical", "passages")].map(|(file, table)| {
            Connection::open(cache.join(format!("{file}-v1.sqlite3")))
                .unwrap()
                .prepare(&format!("SELECT key FROM {table}"))
                .unwrap()
                .query_map([], |r| r.get(0))
                .unwrap()
                .collect::<Result<_, _>>()
                .unwrap()
        })
    }

    #[test]
    fn private_reset_recovery() {
        let Ok(mode) = env::var(CHILD) else {
            let path = env::temp_dir().join(format!("astrograph-reclaim-{}", std::process::id()));
            fs::create_dir(&path).unwrap();
            let output = child(&path.canonicalize().unwrap(), "exercise")
                .output()
                .unwrap();
            assert!(
                output.status.success()
                    && String::from_utf8_lossy(&output.stdout).contains("1 passed"),
                "{output:?}"
            );
            fs::remove_dir_all(path).unwrap();
            return;
        };
        let dir = PathBuf::from(env::var_os("HOME").unwrap());
        let a = dir.join("first");
        let b = dir.join("peer");
        let cache = dir.join("cache");
        if mode == "disabled" {
            assert_eq!(run(&a).unwrap()["status"], "unavailable");
            return;
        }
        if mode == "interrupt" {
            let guard = pin(&cache, true).unwrap();
            guard.try_lock().unwrap();
            let mut db = Connection::open(cache.join("declarations-v1.sqlite3")).unwrap();
            let tx = db
                .transaction_with_behavior(rusqlite::TransactionBehavior::Immediate)
                .unwrap();
            let limits = ranges(generation(&a).unwrap().private.unwrap());
            assert!(reclaim_batch(&tx, "declarations", &limits, STORE_BYTES).is_some());
            // Exit without running destructors or committing the transaction.
            std::process::exit(73);
        }
        for root in [&a, &b] {
            fs::create_dir(root).unwrap();
            fs::write(root.join("x.ts"), "export const samplevalue = 7;").unwrap();
            prepare(root);
        }
        let shared = keys(&cache);
        assert!(
            shared
                .iter()
                .all(|set| !set.is_empty() && set.iter().all(|k| k.len() == 32))
        );
        assert_eq!(reset(&b)["generation"], 1);
        prepare(&b);
        let protected = keys(&cache);
        assert_eq!(reset(&a)["generation"], 1);
        prepare(&a);
        let old = generation(&a).unwrap();
        let full = keys(&cache);
        for i in 0..2 {
            assert!(shared[i].len() < protected[i].len() && protected[i].len() < full[i].len());
        }
        fs::remove_file(cache.join("inventory-v1.sqlite3")).unwrap();
        prepare(&a);
        assert_eq!(reset(&a)["generation"], 1);
        assert!(generation(&a).unwrap() != old);
        assert!(recycle(&a, old).is_none());
        let reader = Index::declarations(&a, false, old).unwrap();
        assert!(recycle(&a, generation(&a).unwrap()).is_none());
        let writer = Index::lexical(&a, true, old).unwrap();
        run(&a).unwrap();
        let pinned = keys(&cache);
        assert!((0..2).all(|i| full[i].is_subset(&pinned[i])));
        drop(reader);
        assert!(recycle(&a, generation(&a).unwrap()).is_none());
        drop(writer);
        assert!(child(&dir, "disabled").status().unwrap().success());
        #[cfg(unix)]
        {
            let lock = cache.join("private.lock");
            fs::hard_link(&lock, cache.join("alias")).unwrap();
            assert_eq!(run(&a).unwrap()["status"], "unavailable");
            fs::remove_file(cache.join("alias")).unwrap();
            fs::remove_file(&lock).unwrap();
            std::os::unix::fs::symlink(cache.join("prepare.lock"), &lock).unwrap();
            assert_eq!(run(&a).unwrap()["status"], "unavailable");
            fs::remove_file(&lock).unwrap();
        }
        let inventory = Connection::open(cache.join("inventory-v1.sqlite3")).unwrap();
        let scope: Vec<u8> = inventory
            .query_row("SELECT scope FROM checkout_generations", [], |row| {
                row.get(0)
            })
            .unwrap();
        inventory
            .execute("UPDATE checkout_generations SET scope=X'12'", [])
            .unwrap();
        assert_eq!(run(&a).unwrap()["status"], "unavailable");
        inventory
            .execute("UPDATE checkout_generations SET scope=?", [scope])
            .unwrap();
        drop(inventory);
        assert_eq!(keys(&cache), pinned);
        assert_eq!(child(&dir, "interrupt").status().unwrap().code(), Some(73));
        assert_eq!(keys(&cache), pinned);
        let busy = Connection::open(cache.join("lexical-v1.sqlite3")).unwrap();
        busy.execute_batch("BEGIN IMMEDIATE").unwrap();
        run(&a).unwrap();
        let partial = keys(&cache);
        assert!(partial[0].len() < pinned[0].len());
        assert_eq!(partial[1], pinned[1]);
        drop(busy);
        prepare(&a);
        prepare(&a);
        let recovered = keys(&cache);
        for i in 0..2 {
            assert_eq!(recovered[i].len(), full[i].len());
            assert!(protected[i].is_subset(&recovered[i]));
            assert!(
                full[i]
                    .difference(&protected[i])
                    .all(|k| !recovered[i].contains(k))
            );
        }
    }

    #[test]
    fn batch_limits_and_namespace_boundaries() {
        let mut db = Connection::open_in_memory().unwrap();
        db.execute_batch("CREATE TABLE passages(key BLOB PRIMARY KEY,payload BLOB) WITHOUT ROWID")
            .unwrap();
        let tag = [4; 64];
        let tx = db.transaction().unwrap();
        let insert = |scope: u8, n: u32, size: i64| {
            let mut key = [4; 96];
            key[32] = scope;
            key[92..].copy_from_slice(&n.to_be_bytes());
            tx.execute(
                "INSERT INTO passages VALUES(?,zeroblob(?))",
                params![key.as_slice(), size],
            )
            .unwrap();
        };
        for i in 0..513 {
            insert(3, i, 1);
        }
        insert(4, 0, 1);
        insert(5, 0, BATCH_BYTES as i64 + 1);
        // SQLite length(TEXT) would count zero bytes before this leading NUL.
        tx.execute("UPDATE passages SET payload=CAST(zeroblob(32) AS TEXT) WHERE key=(SELECT min(key) FROM passages)", []).unwrap();
        assert!(reclaim_batch(&tx, "passages", &ranges(tag), STORE_BYTES).is_none());
        tx.execute(
            "UPDATE passages SET payload=zeroblob(1) WHERE typeof(payload)='text'",
            [],
        )
        .unwrap();
        let batch = || {
            reclaim_batch(&tx, "passages", &ranges(tag), STORE_BYTES)
                .unwrap()
                .count
        };
        assert_eq!(batch(), 512);
        assert_eq!(batch(), 1);
        assert_eq!(batch(), 1);
        assert!(reclaim_batch(&tx, "passages", &ranges(tag), STORE_BYTES).is_none());
        assert_eq!(
            tx.query_row("SELECT count(*) FROM passages", [], |row| row
                .get::<_, i64>(0))
                .unwrap(),
            1
        );
    }
}
