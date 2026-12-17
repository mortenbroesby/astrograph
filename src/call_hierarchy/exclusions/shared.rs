//! Two immutable snapshots. Only explicit preparation writes, under the existing
//! declaration writer lock. Readers pin a stable slot before opening its data.
use super::{Key, MAX_FILES, MAX_PAYLOAD, MAX_RECORD, Record, Session};
use crate::{
    call_hierarchy::{ScanBudget, analysis, reexports, structure},
    declarations::Dialect,
    index,
    repository_inventory::{self, Generation, PreparedRoot},
};
use serde_json::{Value, json};
use std::{
    collections::{HashMap, HashSet},
    ffi::CStr,
    fs::File,
    io::{Read, Write},
    path::{Path, PathBuf},
    sync::mpsc::{self, SyncSender},
    thread::{self, JoinHandle},
};
#[cfg(unix)]
mod auth;
#[cfg(not(unix))]
mod auth {
    use super::*;
    pub(super) fn open(_: &File, _: &CStr, _: bool) -> Option<File> {
        None
    }
    pub(super) fn pending(_: &File) -> Option<File> {
        None
    }
    pub(super) fn cache(_: &Path, _: bool) -> Option<File> {
        None
    }
    pub(super) fn key(_: &Path, _: &Path, _: bool) -> Option<[u8; 32]> {
        None
    }
    pub(super) fn commit(_: &File, _: &CStr) -> Option<()> {
        None
    }
    pub(super) fn exists(_: &File, _: &CStr) -> Option<bool> {
        None
    }
    pub(super) fn discard(_: &File) {}
}
const SLOTS: [&CStr; 2] = [c"0", c"1"];
const PINS: [&CStr; 2] = [c"pin0", c"pin1"];
const LIMIT: usize = 96 * 1024;
const HEADER_BYTES: usize = 32 * 3; // Authentication tag, namespace and owner.
type Digest = [u8; 32];
// Source offsets only. Import candidates and binding evidence stay checkout-local.
type PackedImport = (u32, u32, usize, Vec<(usize, u32, u32)>);
// A number replaces the offsets only if they were omitted for space.
// A null entry has no eligible offsets and should never trigger a retry.
#[derive(serde::Serialize, serde::Deserialize)]
#[serde(untagged)]
enum Offsets {
    Ready(Vec<PackedImport>),
    Deferred(usize),
}
type Row = ([u8; 4], String, Record, Option<Offsets>);

fn pack(statement: &super::ImportStatement) -> PackedImport {
    let names = statement
        .names
        .iter()
        .map(|(n, span)| (*n, span.start, span.end))
        .collect();
    (
        statement.source.start,
        statement.source.end,
        statement.visits,
        names,
    )
}

fn unpack((start, end, visits, tokens): PackedImport) -> super::ImportStatement {
    use crate::source_range::ByteSpan;
    super::ImportStatement {
        source: ByteSpan::new(start, end),
        visits,
        names: tokens
            .into_iter()
            .map(|(n, a, b)| (n, ByteSpan::new(a, b)))
            .collect(),
    }
}

pub(super) struct Pin {
    _guard: File,
    dir: File,
    index: u8,
}
struct Store {
    dir: File,
    key: Digest,
    namespace: Digest,
    owner: Digest,
}

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum SlotPreference {
    Predecessor,
    Unauthenticated,
    Other,
}

struct Destination {
    index: u8,
    _guard: File,
    replaced: bool,
}

impl Store {
    fn new(
        root: &Path,
        captured: &PreparedRoot,
        generation: Generation,
        write: bool,
    ) -> Option<Self> {
        let cache = index::cache_directory(Some(root), false)?;
        // A cache parent can itself contain the checkout (including our slot directory).
        if root.canonicalize().ok()?.starts_with(&cache) {
            return None;
        }
        let dir = auth::cache(&cache, write)?;
        let secret = auth::key(root, &cache, write)?;
        let mut h = blake3::Hasher::new_keyed(&secret);
        h.update(b"astrograph/reference-exclusions/v3");
        h.update(include_bytes!("../../../Cargo.lock"));
        h.update(include_bytes!("shared.rs"));
        h.update(include_bytes!("../analysis.rs"));
        h.update(include_bytes!("../exclusions.rs"));
        h.update(include_bytes!("../structure.rs"));
        h.update(include_bytes!("../reexports.rs"));
        h.update(include_bytes!("../../local_import/use_site.rs"));
        h.update(include_bytes!("../../local_import.rs"));
        h.update(include_bytes!("../../call_hierarchy.rs"));
        crate::declarations::include_cache_inputs(&mut h);
        for name in ["file.js", "file.jsx", "file.ts", "file.tsx"] {
            crate::declarations::include_dialect_cache_inputs(
                &mut h,
                Dialect::from_path(Path::new(name))?,
            );
        }
        let namespace = generation
            .namespace
            .map(|v| *v.as_bytes())
            .unwrap_or_default();
        Some(Self {
            dir,
            key: *h.finalize().as_bytes(),
            namespace,
            owner: captured.owner_tag(),
        })
    }

    fn pin_reader(&self, index: u8) -> Option<File> {
        let guard = auth::open(&self.dir, PINS[index as usize], false)?;
        guard.try_lock_shared().ok()?;
        Some(guard)
    }

    fn exclusive_destination(&self, index: u8, replaced: bool) -> Option<Destination> {
        let guard = auth::open(&self.dir, PINS[index as usize], true)?;
        guard.try_lock().ok()?;
        Some(Destination {
            index,
            _guard: guard,
            replaced,
        })
    }

    fn read(&self, i: u8) -> Option<Vec<u8>> {
        let file = auth::open(&self.dir, SLOTS[i as usize], false)?;
        let mut bytes = Vec::new();
        file.take(LIMIT as u64 + 1).read_to_end(&mut bytes).ok()?;
        if !(HEADER_BYTES..=LIMIT).contains(&bytes.len())
            || blake3::keyed_hash(&self.key, &bytes[32..]).as_bytes() != &bytes[..32]
        {
            return None;
        }
        Some(bytes)
    }
    fn load(&self, i: u8) -> Option<Session> {
        let pin = self.pin_reader(i)?;
        let bytes = self.read(i)?;
        if bytes[32..64] != self.namespace {
            return None;
        }
        let rows: Vec<Row> = serde_json::from_slice(&bytes[HEADER_BYTES..]).ok()?;
        if rows.len() > MAX_FILES {
            return None;
        }
        let mut session = Session::default();
        for (dialect, hex, mut record, imports) in rows {
            let hash = blake3::Hash::from_hex(hex).ok()?;
            match imports {
                Some(Offsets::Ready(spans)) => session
                    .retain_imports((dialect, hash), &spans.into_iter().map(unpack).collect()),
                Some(Offsets::Deferred(n @ 1..=LIMIT)) => {
                    session.missing.insert((dialect, hash), n);
                }
                Some(Offsets::Deferred(_)) => return None,
                None => {}
            }
            record.shared = true;
            let size = record.payload_bytes();
            session.bytes += size;
            if size > MAX_RECORD
                || session.bytes > MAX_PAYLOAD
                || session.records.insert((dialect, hash), record).is_some()
            {
                return None;
            }
        }
        session.pin = Some(Pin {
            _guard: pin,
            dir: self.dir.try_clone().ok()?,
            index: i,
        });
        Some(session)
    }
    fn touch(dir: &File, i: u8) {
        // A single advisory bit avoids relying on the wall clock or retaining a history.
        if let Some(mut f) = auth::open(dir, c"last", true) {
            let _ = f.write_all(&[i]);
        }
    }

    fn destination(&self, source: Option<u8>) -> Option<Destination> {
        let mut last = [0];
        if let Some(mut f) = auth::open(&self.dir, c"last", false) {
            let _ = f.read_exact(&mut last);
        }
        // A vacant store starts in slot 1. Readers and writers both prefer
        // slot 0, so touching a pinned seed cannot hide its expansion.
        let mut choices = Vec::new();
        let mut shared_slots = 0;
        for i in [0, 1] {
            let exists = auth::exists(&self.dir, SLOTS[i as usize])?;
            let preference = match self.read(i) {
                Some(bytes) if bytes[32..64] == self.namespace => {
                    // Never overwrite a snapshot we could not pin and load.
                    if source != Some(i) {
                        return None;
                    }
                    return self.exclusive_destination(i, false);
                }
                Some(bytes) if bytes[32..64] == [0; 32] => {
                    shared_slots += 1;
                    SlotPreference::Other
                }
                Some(bytes)
                    if self.namespace != [0; 32] && bytes[64..HEADER_BYTES] == self.owner =>
                {
                    SlotPreference::Predecessor
                }
                None => SlotPreference::Unauthenticated,
                _ => SlotPreference::Other,
            };
            choices.push((preference, i, exists));
        }
        // Do not spill a reset into an unrelated slot while its predecessor is pinned.
        if choices
            .iter()
            .any(|&(rank, ..)| rank == SlotPreference::Predecessor)
        {
            choices.retain(|&(rank, _, exists)| rank == SlotPreference::Predecessor || !exists);
        }
        // With two authenticated shared slots, readers always open slot 0
        // first. A late touch by a seed reader must not evict that expansion.
        // The exclusive pin below still decides which slots can be reclaimed.
        let preferred = if shared_slots == 2 { 0 } else { last[0] & 1 };
        choices
            .sort_by_key(|&(rank, i, exists)| (rank, if exists { i == preferred } else { i == 0 }));
        choices
            .into_iter()
            .find_map(|(_, i, exists)| self.exclusive_destination(i, exists))
    }

    fn expansion(&self, data: &Collected) -> Option<Destination> {
        if self.namespace != [0; 32]
            || data.slot != Some(1)
            || data.added == 0
            // Count distinct admitted facts. Unknown inputs and duplicate
            // paths cannot turn a replacement into a larger working set.
            || data.reused == 0
            || data.reused + data.added <= data.previous.len()
        {
            return None;
        }
        // Only a sibling can extend a shared seed. Keep changes by its own
        // checkout deferred, including edits to one of two identical files.
        let _seed = self.pin_reader(1)?;
        let bytes = self.read(1)?;
        if bytes[32..64] != self.namespace || bytes[64..HEADER_BYTES] == self.owner {
            return None;
        }
        let destination = self.exclusive_destination(0, false)?;
        (!auth::exists(&self.dir, SLOTS[0])?).then_some(destination)
    }

    fn publish(
        &self,
        captured: &PreparedRoot,
        generation: Generation,
        data: &Collected,
    ) -> Option<(usize, bool, bool)> {
        let destination = self
            .destination(data.slot)
            .or_else(|| self.expansion(data))?;
        let i = destination.index;
        let Admission {
            rows: admitted,
            written,
            evicted,
            deferred,
            restored,
        } = pack_snapshot(data, LIMIT, destination.replaced)?;
        // The extra slot is for a complete extension, never for a partial
        // replacement that drops a record or loses prepared offsets.
        if data.slot == Some(1) && i == 0 && (evicted || deferred || written != data.added) {
            return None;
        }
        if written == 0 && !restored {
            return None;
        }
        let mut bytes = Vec::with_capacity(LIMIT);
        bytes.resize(32, 0);
        bytes.extend_from_slice(&self.namespace);
        bytes.extend_from_slice(&self.owner);
        bytes.push(b'[');
        for (i, row) in admitted.into_iter().enumerate() {
            if i > 0 {
                bytes.push(b',');
            }
            bytes.extend_from_slice(&row);
        }
        bytes.push(b']');
        let tag = blake3::keyed_hash(&self.key, &bytes[32..]);
        bytes[..32].copy_from_slice(tag.as_bytes());
        let mut file = auth::pending(&self.dir)?;
        let result = (|| {
            file.write_all(&bytes).ok()?;
            file.sync_all().ok()?;
            captured.publish(generation, || auth::commit(&self.dir, SLOTS[i as usize]))
        })();
        if result.is_none() {
            auth::discard(&self.dir);
            return None;
        }
        Self::touch(&self.dir, i);
        Some((written, evicted, deferred))
    }
}

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum Priority {
    CurrentHit,
    CurrentAddition,
    History,
}

struct Admission {
    rows: Vec<Vec<u8>>,
    written: usize,
    evicted: bool,
    deferred: bool,
    restored: bool,
}

fn pack_snapshot(data: &Collected, limit: usize, replaced: bool) -> Option<Admission> {
    let mut evicted = replaced || data.history_dropped;
    // Reserve room for current hits first. Keep previous versions for reverts
    // whenever space permits. A large row must not discard an entire publication.
    let mut rows: Vec<_> = data
        .session
        .records
        .iter()
        .map(|(key, r)| {
            let rank = if !data.seen.contains(key) {
                Priority::History
            } else if data.previous.contains(key) {
                Priority::CurrentHit
            } else {
                Priority::CurrentAddition
            };
            (rank, *key, r)
        })
        .collect();
    rows.sort_by_key(|(rank, key, _)| (*rank, key.0, *key.1.as_bytes()));
    let split = rows.partition_point(|(rank, _, _)| *rank != Priority::History);
    // Each row pays for a comma. The first row pays for '[' instead.
    let mut room = limit.checked_sub(HEADER_BYTES + 1)?; // Reserve ']'.
    let mut admitted = Vec::new();
    let mut written = 0;
    let mut deferred = false;
    let mut restored = false;
    for group in [&rows[..split], &rows[split..]] {
        let mut offsets = Vec::new();
        for &(rank, key, record) in group {
            let full = data
                .session
                .import_records
                .get(&key)
                .map(|items| encode(key, record, items))
                .transpose()
                .ok()?;
            let needed = full
                .as_ref()
                .map(Vec::len)
                .or_else(|| data.session.missing.get(&key).copied())
                .unwrap_or_default();
            let basic = serde_json::to_vec(&(
                key.0,
                key.1.to_hex().as_str(),
                record,
                (needed != 0).then_some(needed),
            ))
            .ok()?;
            if basic.len() >= room {
                if rank == Priority::CurrentHit {
                    return None;
                }
                evicted |= rank == Priority::History;
                continue;
            }
            room -= basic.len() + 1;
            if needed != 0 {
                offsets.push((admitted.len(), key, needed, full));
            }
            admitted.push(basic);
            written += usize::from(rank == Priority::CurrentAddition);
        }
        // Keep ready spans before paying to reconstruct omissions. History
        // gets only the space left after the current working set.
        offsets.sort_by_key(|(_, _, _, full)| full.is_none());
        for (index, key, needed, full) in offsets {
            let available = room + admitted[index].len();
            let current = data.seen.contains(&key);
            if needed <= available {
                let row = match full {
                    Some(row) => row,
                    None if current => {
                        // Abandon publication if the source changed during
                        // repair. Keep the prior snapshot for a later retry.
                        restored = true;
                        data.refill(key, needed)?
                    }
                    None => continue,
                };
                admitted[index] = row;
                room = available - needed;
                continue;
            }
            evicted |= !current && full.is_some();
            deferred |= current;
        }
    }
    Some(Admission {
        rows: admitted,
        written,
        evicted,
        deferred,
        restored,
    })
}

impl Record {
    fn payload_bytes(&self) -> usize {
        self.names
            .iter()
            .map(|name| size_of::<Box<str>>() + name.len())
            .sum()
    }
}

impl Session {
    fn discard_history(&mut self, key: Key) {
        if let Some(record) = self.records.remove(&key) {
            self.bytes -= record.payload_bytes();
        }
        if let Some(spans) = self.import_records.remove(&key) {
            self.import_bytes -= std::mem::size_of_val(&*spans)
                + spans
                    .iter()
                    .map(|s| std::mem::size_of_val(&*s.names))
                    .sum::<usize>();
        }
        self.missing.remove(&key);
    }

    fn adopt(&mut self, loaded: Self) {
        let before = self.records.len() + self.import_records.len();
        for (key, record) in loaded.records {
            if self.records.len() >= MAX_FILES {
                break;
            }
            if self.records.contains_key(&key) {
                continue;
            }
            let size = record.payload_bytes();
            if self.bytes + size <= MAX_PAYLOAD {
                self.bytes += size;
                self.records.insert(key, record);
            }
        }
        for (key, spans) in loaded.import_records {
            if !self.import_records.contains_key(&key) {
                self.retain_imports(key, &spans);
            }
        }
        // A duplicate-only or full session has no dependency on this slot.
        if self.records.len() + self.import_records.len() > before {
            self.pin = loaded.pin;
        }
    }

    pub(in crate::call_hierarchy) fn refresh(&mut self, root: &Path) {
        let (Some(generation), Some(captured)) = repository_inventory::generation_with_root(root)
        else {
            *self = Self::default();
            return;
        };
        let scope = (captured, generation.namespace);
        if self.scope.as_ref() != Some(&scope) {
            *self = Self::default();
        } else if let Some(pin) = &self.pin {
            Store::touch(&pin.dir, pin.index);
            return;
        }
        // A sibling may have published while this session was serving live
        // requests. Retry unpinned misses without erasing checkout-local work.
        if let Some(store) = Store::new(root, &scope.0, generation, false) {
            for i in 0..2 {
                if let Some(loaded) = store.load(i) {
                    if self.records.is_empty() && self.import_records.is_empty() {
                        *self = loaded;
                    } else {
                        self.adopt(loaded);
                    }
                    if self.pin.is_some() {
                        Store::touch(&store.dir, i);
                    }
                    break;
                }
            }
        }
        self.scope = Some(scope);
    }
}

struct Input {
    path: PathBuf,
    source: String,
    tree: Option<tree_sitter::Tree>,
    key: Key,
}
pub(super) fn encode(
    key: Key,
    record: &Record,
    items: &[super::ImportStatement],
) -> serde_json::Result<Vec<u8>> {
    let spans = items.iter().map(pack).collect::<Vec<_>>();
    serde_json::to_vec(&(key.0, key.1.to_hex().as_str(), record, spans))
}

struct Collected {
    root: PathBuf,
    retry: HashMap<Key, PathBuf>,
    session: Session,
    store: Store,
    reused: usize,
    added: usize,
    duplicates: usize,
    slot: Option<u8>,
    seen: HashSet<Key>,
    previous: HashSet<Key>,
    history_dropped: bool,
}
// A later input may still use any prior record. Stage only independently
// admitted misses in the snapshot encoding until membership is known.
#[derive(Default)]
struct Overflow {
    rows: Vec<Staged>,
    ready: Vec<usize>,
    bytes: usize,
}

struct Staged {
    key: Key,
    path: PathBuf,
    record: Vec<u8>,
    needed: Option<usize>,
    offsets: Option<Vec<u8>>,
}

impl Overflow {
    fn capture(&mut self, root: &Path, input: Input, hops: &reexports::Hops) {
        let key = input.key;
        let mut single = Session {
            preparing: true,
            ..Session::default()
        };
        let path = Collected::scan(root, input, &mut single, hops);
        let Some(record) = single.records.get(&key) else {
            return;
        };
        self.stage(
            key,
            path,
            record,
            single.import_records.get(&key).map(AsRef::as_ref),
            LIMIT,
        );
    }

    fn stage(
        &mut self,
        key: Key,
        path: PathBuf,
        record: &Record,
        items: Option<&[super::ImportStatement]>,
        limit: usize,
    ) {
        let Ok(record) = serde_json::to_vec(record) else {
            return;
        };
        // Make room for basic facts first. A displaced offset can use the
        // existing digest-checked refill if the final publication has space.
        while self.bytes + record.len() > limit {
            let Some(i) = self.ready.pop() else { return };
            let displaced = &mut self.rows[i];
            displaced.offsets = None;
            self.bytes -= displaced.needed.expect("ready offsets have a row charge");
        }
        self.bytes += record.len();
        let mut needed = None;
        let offsets = items.and_then(|items| {
            let key_bytes = serde_json::to_vec(&(key.0, key.1.to_hex().as_str())).ok()?;
            let packed: Vec<_> = items.iter().map(pack).collect();
            let bytes = serde_json::to_vec(&packed).ok()?;
            // Charge the same compact JSON row as encode: the key tuple's
            // brackets enclose all four fields, with two more commas.
            let charge = key_bytes.len() + record.len() + bytes.len() + 2;
            needed = Some(charge);
            if self.bytes + charge > limit {
                return None;
            }
            self.ready.push(self.rows.len());
            self.bytes += charge;
            Some(bytes)
        });
        self.rows.push(Staged {
            key,
            path,
            record,
            needed,
            offsets,
        });
    }

    fn admit(
        self,
        session: &mut Session,
        previous: &HashSet<Key>,
        seen: &HashSet<Key>,
        retry: &mut HashMap<Key, PathBuf>,
    ) -> bool {
        if self.rows.is_empty() {
            return false;
        }
        let mut unused: Vec<_> = previous.difference(seen).copied().collect();
        unused.sort_unstable_by_key(|key| (key.0, *key.1.as_bytes()));
        let mut dropped = false;
        for Staged {
            key,
            path,
            record,
            needed,
            offsets,
        } in self.rows
        {
            let Some(&old) = unused.last() else { break };
            let Ok(record) = serde_json::from_slice::<Record>(&record) else {
                continue;
            };
            let size = record.payload_bytes();
            if session.bytes + size > MAX_PAYLOAD + session.records[&old].payload_bytes() {
                continue;
            }
            unused.pop();
            session.discard_history(old);
            dropped = true;
            session.bytes += size;
            session.records.insert(key, record);
            if let Some(needed) = needed {
                if let Some(items) = offsets
                    .and_then(|bytes| serde_json::from_slice::<Vec<PackedImport>>(&bytes).ok())
                {
                    session.retain_imports(key, &items.into_iter().map(unpack).collect());
                }
                if !session.import_records.contains_key(&key) {
                    session.missing.insert(key, needed);
                    retry.insert(key, path);
                }
            }
        }
        dropped
    }
}

impl Collected {
    fn refill(&self, key: Key, needed: usize) -> Option<Vec<u8>> {
        let path = self.retry.get(&key)?;
        let dialect = Dialect::from_path(path)?;
        let source = crate::search::read_source(&self.root, path)?;
        if (dialect.key_bytes(), blake3::hash(source.as_bytes())) != key {
            return None;
        }
        let spans = reexports::collect_import_spans(dialect, &source)?;
        let row = encode(key, self.session.records.get(&key)?, &spans).ok()?;
        (row.len() == needed).then_some(row)
    }

    fn scan(root: &Path, input: Input, session: &mut Session, hops: &reexports::Hops) -> PathBuf {
        // Empty selection cannot match an identifier. Admission still requires
        // the normal source-only proof and rejects consulted resolution.
        let mut budget = ScanBudget::new();
        budget.follow_packages = true;
        let demand = structure::Demand::References(Path::new(""), "", hops);
        let _ = analysis::scan(
            root,
            &input.path,
            &[],
            (input.source, input.tree),
            &mut budget,
            (demand, analysis::ImportMode::Live),
            Some(session),
        );
        input.path
    }

    fn run(store: Store, root: &Path, rx: mpsc::Receiver<Input>) -> Self {
        let slot = (0..2).find_map(|i| Some((i, store.load(i)?)));
        let (slot, mut session) = slot.map(|(i, s)| (Some(i), s)).unwrap_or_default();
        let previous: HashSet<Key> = session.records.keys().copied().collect();
        let mut overflow = Overflow::default();
        session.preparing = true;
        let mut seen = HashSet::new();
        let mut retry = HashMap::new();
        let mut reused = 0;
        let mut duplicates = 0;
        let hops = reexports::Hops::default();
        for input in rx {
            if !seen.insert(input.key) {
                duplicates += 1;
                continue;
            }
            if session.records.contains_key(&input.key) {
                if session.missing.contains_key(&input.key) {
                    retry.insert(input.key, input.path);
                }
                reused += 1;
                continue;
            }
            if session.records.len() < MAX_FILES {
                let key = input.key;
                let path = Self::scan(root, input, &mut session, &hops);
                if session.missing.contains_key(&key) {
                    retry.insert(key, path);
                }
            } else if reused + overflow.rows.len() < previous.len() {
                overflow.capture(root, input, &hops);
            }
        }
        let history_dropped = overflow.admit(&mut session, &previous, &seen, &mut retry);
        let added = session
            .records
            .keys()
            .filter(|key| !previous.contains(key))
            .count();
        Self {
            root: root.to_owned(),
            retry,
            store,
            session,
            reused,
            added,
            duplicates,
            seen,
            previous,
            history_dropped,
            slot,
        }
    }
}
#[derive(Default)]
pub(crate) struct Preparation {
    pub(crate) inputs: usize,
    worker: Option<(SyncSender<Input>, JoinHandle<Collected>)>,
}
impl Preparation {
    pub(crate) fn new(
        root: &Path,
        captured: Option<&PreparedRoot>,
        generation: Generation,
    ) -> Self {
        let start = || {
            let store = Store::new(root, captured?, generation, true)?;
            auth::discard(&store.dir);
            let (tx, rx) = mpsc::sync_channel(1);
            let root = root.to_owned();
            let join = thread::Builder::new()
                .spawn(move || Collected::run(store, &root, rx))
                .ok()?;
            Some((tx, join))
        };
        Self {
            inputs: 0,
            worker: start(),
        }
    }
    pub(crate) fn active(&self) -> bool {
        self.worker.is_some()
    }
    pub(crate) fn submit(
        &self,
        path: PathBuf,
        syntax: Dialect,
        source: String,
        tree: Option<tree_sitter::Tree>,
    ) {
        if let Some((tx, _)) = &self.worker {
            let key = (syntax.key_bytes(), blake3::hash(source.as_bytes()));
            let _ = tx.send(Input {
                path,
                source,
                tree,
                key,
            });
        }
    }
    pub(crate) fn finish(
        self,
        registered: bool,
        clipped: bool,
        captured: Option<&PreparedRoot>,
        generation: Generation,
    ) -> Value {
        let result = self.worker.and_then(|(tx, worker)| {
            drop(tx);
            worker.join().ok()
        });
        let mut reused = 0;
        let mut written = 0;
        let mut gaps = self.inputs;
        let mut evicted = false;
        let mut deferred = false;
        let available = result.is_some();
        if let Some(mut data) = result {
            gaps -= data.duplicates;
            if let Some(root) = captured.filter(|_| registered) {
                reused = data.reused;
                deferred = !data.retry.is_empty();
                if data.added > 0 || (deferred && !data.previous.is_subset(&data.seen)) {
                    drop(data.session.pin.take());
                    match data.store.publish(root, generation, &data) {
                        Some((count, replaced, pending)) => {
                            written = count;
                            deferred = pending || count < data.added;
                            evicted = replaced
                        }
                        None => deferred = true,
                    }
                } else if let Some(i) = data.slot {
                    Store::touch(&data.store.dir, i)
                }
            }
        }
        let status = if !registered || (self.inputs > 0 && !available) {
            "unavailable"
        } else if clipped || gaps > written + reused {
            "partial"
        } else {
            "complete"
        };
        json!({"status":status,"written":written,"reused":reused,"unprepared":gaps-written-reused,"deferred":deferred,"evicted":evicted})
    }
}

#[cfg(all(test, unix))]
mod tests;
