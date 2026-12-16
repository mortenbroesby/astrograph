use crate::{search, walker};
use std::collections::VecDeque;
use std::hash::{BuildHasher, RandomState};
use std::io;
use std::ops::Range;
use std::path::{Path, PathBuf};
use std::sync::Arc;

pub(crate) struct Selection {
    path: PathBuf,
    bytes: Range<usize>,
    source: Arc<str>,
    first: usize,
    last: usize,
}

#[derive(Default)]
pub(crate) struct Store {
    key: RandomState,
    next: u64,
    entries: VecDeque<(String, Selection)>,
}

impl Store {
    pub(crate) fn prepare(&mut self, hit: &search::Hit, source: Arc<str>) -> (String, Selection) {
        // A process-local key makes handles from other sessions independent.
        let handle = format!("{:016x}-{:x}", self.key.hash_one(self.next), self.next);
        self.next = self.next.wrapping_add(1);
        (
            handle,
            Selection {
                path: hit.path.clone(),
                bytes: hit.bytes.clone(),
                first: hit.first,
                last: hit.last,
                source,
            },
        )
    }

    pub(crate) fn commit(&mut self, entry: (String, Selection)) {
        if self.entries.len() == 32 {
            self.entries.pop_front();
        }
        self.entries.push_back(entry);
    }

    pub(crate) fn read(&self, root: &Path, handle: &str) -> io::Result<Read> {
        let Some((_, selected)) = self.entries.iter().find(|(id, _)| id == handle) else {
            return Ok(Read::Stale);
        };
        if !walker::discover(root)?.contains(&selected.path) {
            return Ok(Read::Stale);
        }
        let Some(current) = search::read_source(root, &selected.path) else {
            return Ok(Read::Stale);
        };
        if current != *selected.source {
            return Ok(Read::Stale);
        }
        Ok(Read::Current(search::Hit {
            matched: Vec::new(),
            path: selected.path.clone(),
            bytes: selected.bytes.clone(),
            first: selected.first,
            last: selected.last,
            text: current[selected.bytes.clone()].to_owned(),
            snapshot: None,
        }))
    }
}

pub(crate) enum Read {
    Current(search::Hit),
    Stale,
}
