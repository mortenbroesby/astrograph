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
    collections::HashSet,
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
type Digest = [u8; 32];
// Source offsets only. Import candidates and binding evidence stay checkout-local.
type PackedImport = (u32, u32, usize, Vec<(usize, u32, u32)>);
type Row = ([u8; 4], String, Record, Option<Vec<PackedImport>>);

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
        h.update(b"astrograph/reference-exclusions/v2");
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
        let owner = generation
            .namespace
            .map(|_| captured.owner_tag())
            .unwrap_or_default();
        Some(Self {
            dir,
            key: *h.finalize().as_bytes(),
            namespace,
            owner,
        })
    }
    fn pin(&self, i: u8, writer: bool) -> Option<File> {
        let guard = auth::open(&self.dir, PINS[i as usize], writer)?;
        if writer {
            guard.try_lock().ok()?
        } else {
            guard.try_lock_shared().ok()?
        }
        Some(guard)
    }
    fn read(&self, i: u8) -> Option<Vec<u8>> {
        let file = auth::open(&self.dir, SLOTS[i as usize], false)?;
        let mut bytes = Vec::new();
        file.take(LIMIT as u64 + 1).read_to_end(&mut bytes).ok()?;
        if !(96..=LIMIT).contains(&bytes.len())
            || blake3::keyed_hash(&self.key, &bytes[32..]).as_bytes() != &bytes[..32]
        {
            return None;
        }
        Some(bytes)
    }
    fn load(&self, i: u8) -> Option<Session> {
        let pin = self.pin(i, false)?;
        let bytes = self.read(i)?;
        if bytes[32..64] != self.namespace {
            return None;
        }
        let rows: Vec<Row> = serde_json::from_slice(&bytes[96..]).ok()?;
        if rows.len() > MAX_FILES {
            return None;
        }
        let mut session = Session::default();
        for (dialect, hex, mut record, imports) in rows {
            let hash = blake3::Hash::from_hex(hex).ok()?;
            if let Some(spans) = imports {
                session.retain_imports((dialect, hash), &spans.into_iter().map(unpack).collect());
            }
            record.shared = true;
            let size = record
                .names
                .iter()
                .map(|name| size_of::<Box<str>>() + name.len())
                .sum::<usize>();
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

    fn destination(&self) -> Option<(u8, File, bool)> {
        let mut last = [0];
        if let Some(mut f) = auth::open(&self.dir, c"last", false) {
            let _ = f.read_exact(&mut last);
        }
        let mut choices = Vec::new();
        for i in [1 - (last[0] & 1), last[0] & 1] {
            let exists = auth::exists(&self.dir, SLOTS[i as usize])?;
            let rank = match self.read(i) {
                Some(bytes) if bytes[32..64] == self.namespace => {
                    return Some((i, self.pin(i, true)?, false));
                }
                Some(bytes) if self.owner != [0; 32] && bytes[64..96] == self.owner => 0,
                None => 1,
                _ => 2,
            };
            choices.push((rank, i, exists));
        }
        // Do not spill a reset into an unrelated slot while its predecessor is pinned.
        if choices.iter().any(|c| c.0 == 0) {
            choices.retain(|c| c.0 == 0 || !c.2);
        }
        choices.sort_by_key(|c| c.0);
        choices
            .into_iter()
            .find_map(|(_, i, exists)| Some((i, self.pin(i, true)?, exists)))
    }

    fn publish(
        &self,
        captured: &PreparedRoot,
        generation: Generation,
        data: &Collected,
    ) -> Option<(usize, bool)> {
        let (i, _pin, mut evicted) = self.destination()?;
        // Reserve room for current hits first. Keep previous versions for reverts
        // whenever space permits. A large row must not discard an entire publication.
        let mut rows: Vec<_> = data
            .session
            .records
            .iter()
            .map(|(key, r)| {
                let rank = if !data.seen.contains(key) {
                    2
                } else {
                    usize::from(!data.previous.contains(key))
                };
                (rank, (key.0, *key.1.as_bytes(), r))
            })
            .collect();
        rows.sort_by_key(|(rank, row)| (*rank, row.0, row.1));
        // Reserve every admitted exclusion before spending space on optional offsets.
        let mut room = LIMIT - 98; // tag, scope, owner and enclosing array
        let mut admitted = Vec::new();
        let mut written = 0;
        for (rank, (dialect, digest, record)) in rows {
            let hash = blake3::Hash::from(digest);
            let basic = serde_json::to_vec(&(dialect, hash.to_hex().as_str(), record, ())).ok()?;
            let required = basic.len() + usize::from(!admitted.is_empty());
            if required > room {
                if rank == 0 {
                    return None;
                }
                evicted |= rank == 2;
                continue;
            }
            room -= required;
            admitted.push(((dialect, hash), basic));
            written += usize::from(rank == 1);
        }
        if written == 0 {
            return None;
        }
        let mut bytes = Vec::with_capacity(LIMIT);
        bytes.resize(32, 0);
        bytes.extend_from_slice(&self.namespace);
        bytes.extend_from_slice(&self.owner);
        bytes.push(b'[');
        for (i, (key, basic)) in admitted.into_iter().enumerate() {
            if i > 0 {
                bytes.push(b',');
            }
            if let Some(items) = data.session.import_records.get(&key) {
                let row = data.session.records.get(&key)?;
                let spans = items.iter().map(pack).collect::<Vec<_>>();
                let full =
                    serde_json::to_vec(&(key.0, key.1.to_hex().as_str(), row, spans)).ok()?;
                if full.len() <= basic.len() + room {
                    room = room + basic.len() - full.len();
                    bytes.extend_from_slice(&full);
                    continue;
                }
            }
            bytes.extend_from_slice(&basic);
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
        Some((written, evicted))
    }
}

impl Session {
    pub(in crate::call_hierarchy) fn refresh(&mut self, root: &Path) {
        let (Some(generation), Some(captured)) = repository_inventory::generation_with_root(root)
        else {
            *self = Self::default();
            return;
        };
        let scope = (captured, generation.namespace);
        if self.scope.as_ref() == Some(&scope) {
            if let Some(pin) = &self.pin {
                Store::touch(&pin.dir, pin.index);
            }
            return;
        }
        *self = Self::default();
        if let Some(store) = Store::new(root, &scope.0, generation, false) {
            for i in 0..2 {
                if let Some(loaded) = store.load(i) {
                    *self = loaded;
                    Store::touch(&store.dir, i);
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
struct Collected {
    session: Session,
    store: Store,
    reused: usize,
    added: usize,
    duplicates: usize,
    slot: Option<u8>,
    seen: HashSet<Key>,
    previous: HashSet<Key>,
}
impl Collected {
    fn run(store: Store, root: &Path, rx: mpsc::Receiver<Input>) -> Self {
        let slot = (0..2).find_map(|i| Some((i, store.load(i)?)));
        let (slot, mut session) = slot.map(|(i, s)| (Some(i), s)).unwrap_or_default();
        let previous: HashSet<Key> = session.records.keys().copied().collect();
        let initial = previous.len();
        session.preparing = true;
        let mut seen = HashSet::new();
        let mut reused = 0;
        let mut duplicates = 0;
        let hops = reexports::Hops::default();
        for input in rx {
            if !seen.insert(input.key) {
                duplicates += 1;
                continue;
            }
            if session.records.contains_key(&input.key) {
                reused += 1;
                continue;
            }
            // Empty selection cannot match an identifier. Admission still requires
            // the normal source-only proof and rejects consulted resolution.
            let mut budget = ScanBudget::new();
            budget.follow_packages = true;
            let demand = structure::Demand::References(Path::new(""), "", &hops);
            let _ = analysis::scan(
                root,
                &input.path,
                &[],
                (input.source, input.tree),
                &mut budget,
                (demand, analysis::ImportMode::Live),
                Some(&mut session),
            );
        }
        let added = session.records.len() - initial;
        Self {
            store,
            session,
            reused,
            added,
            duplicates,
            seen,
            previous,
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
                if data.added > 0 {
                    drop(data.session.pin.take());
                    match data.store.publish(root, generation, &data) {
                        Some((count, replaced)) => {
                            written = count;
                            deferred = count < data.added;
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
