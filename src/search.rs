use crate::walker;
use globset::GlobMatcher;
use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::io;
use std::path::{Component, Path, PathBuf};

pub(crate) const MAX_EXCERPT: usize = 4096;
// Unlisted text formats can be selected with the caller's include glob.
const SOURCE_EXTENSIONS: &[&str] = &[
    "js", "jsx", "ts", "tsx", "mjs", "cjs", "mts", "cts", "vue", "svelte", "cs", "fs", "fsx", "vb",
    "razor", "cshtml", "rs", "py", "go", "java", "kt", "kts", "rb", "php", "swift", "c", "h",
    "cpp", "hpp",
];
const BLOCK: usize = 12;
const MAX_FILE: usize = 512 * 1024;

fn words(text: &str) -> Vec<String> {
    let mut words = Vec::new();
    for identifier in text
        .split(|c: char| !c.is_alphanumeric())
        .filter(|s| !s.is_empty())
    {
        let whole = identifier.to_lowercase();
        let mut start = 0;
        let mut was_lower = false;
        for (i, c) in identifier.char_indices() {
            if c.is_uppercase() && was_lower {
                words.push(identifier[start..i].to_lowercase());
                start = i;
            }
            was_lower = c.is_lowercase() || c.is_numeric();
        }
        if start > 0 {
            words.push(identifier[start..].to_lowercase());
        }
        words.push(whole);
    }
    words
}

pub(crate) fn read_source(root: &Path, path: &Path) -> Option<String> {
    if !path
        .components()
        .all(|p| matches!(p, Component::Normal(s) if !s.to_string_lossy().starts_with(".")))
    {
        return None;
    }
    let file = root.join(path);
    if file.canonicalize().ok()? != file || !file.symlink_metadata().ok()?.is_file() {
        return None;
    }
    use io::Read;
    let mut bytes = Vec::new();
    fs::File::open(file)
        .ok()?
        .take((MAX_FILE + 1) as u64)
        .read_to_end(&mut bytes)
        .ok()?;
    if bytes.len() > MAX_FILE || bytes.contains(&0) {
        return None;
    }
    String::from_utf8(bytes).ok()
}

#[derive(serde::Serialize, serde::Deserialize)]
struct Passage {
    len: usize,
    frequencies: BTreeMap<String, usize>,
}

#[derive(Default)]
pub(crate) struct Warmup {
    sources: Vec<String>,
    bytes: usize,
    worker: Option<std::thread::JoinHandle<()>>,
}

impl Warmup {
    fn retain(&mut self, source: String) {
        if self
            .worker
            .as_ref()
            .is_some_and(|worker| !worker.is_finished())
            || self.sources.len() >= 4096
            || self.bytes + source.len() > 8 * 1024 * 1024
        {
            return;
        }
        self.bytes += source.len();
        self.sources.push(source);
    }

    pub(crate) fn after_flush(&mut self, root: &Path) {
        if self.sources.is_empty() {
            return;
        }
        let sources = std::mem::take(&mut self.sources);
        self.bytes = 0;
        let root = root.to_owned();
        self.worker = std::thread::Builder::new()
            .name("lexical-index".into())
            .spawn(move || {
                let Some(index) = crate::index::Index::lexical(&root, true) else {
                    return;
                };
                for source in sources {
                    let key = index.key(false, &source);
                    let lines: Vec<_> = source.split_inclusive('\n').collect();
                    let passages: Vec<_> = lines
                        .chunks(BLOCK)
                        .map(|chunk| {
                            let tokens = words(&chunk.concat());
                            let len = tokens.len();
                            let mut frequencies = BTreeMap::new();
                            for token in tokens {
                                *frequencies.entry(token).or_default() += 1;
                            }
                            Passage { len, frequencies }
                        })
                        .collect();
                    index.write(&key, &passages);
                }
            })
            .ok();
    }

    pub(crate) fn finish(self) {
        if let Some(worker) = self.worker {
            let _ = worker.join();
        }
    }
}

struct Block {
    path: PathBuf,
    first: usize,
    text: String,
    counts: Vec<usize>,
    len: usize,
}

pub(crate) struct Hit {
    pub snapshot: Option<std::sync::Arc<str>>,
    pub path: PathBuf,
    pub first: usize,
    pub last: usize,
    pub bytes: std::ops::Range<usize>,
    pub text: String,
}

pub(crate) struct SearchResult {
    pub hits: Vec<Hit>,
    pub partial: bool,
}

pub(crate) fn search(
    root: &Path,
    query: &str,
    limit: usize,
    include: Option<&GlobMatcher>,
    warmup: &mut Warmup,
) -> io::Result<SearchResult> {
    let enabled = std::env::var_os("ASTROGRAPH_CACHE_DIR").is_some();
    let index = enabled
        .then(|| crate::index::Index::lexical(root, false))
        .flatten();
    let mut reused = 0usize;
    let mut scanned = 0usize;
    let mut partial = false;
    let terms: BTreeSet<_> = words(query).into_iter().collect();
    let terms: Vec<_> = terms.iter().collect();
    let mut candidates = Vec::new();
    let mut df = vec![0; terms.len()];
    let mut documents = 0_usize;
    let mut total_len = 0_usize;
    for name in walker::discover(root)? {
        let path = name.as_path();
        if path.to_str().is_none() {
            partial = true;
            continue;
        }
        let eligible = match include {
            Some(pattern) => pattern.is_match(path),
            None => path
                .extension()
                .and_then(|ext| ext.to_str())
                .is_some_and(|ext| {
                    SOURCE_EXTENSIONS
                        .iter()
                        .any(|value| ext.eq_ignore_ascii_case(value))
                }),
        };
        if !eligible {
            continue;
        }
        let Some(source) = read_source(root, path) else {
            partial = true;
            continue;
        };
        let path_words = words(&path.to_string_lossy());
        let cached: Option<Vec<Passage>> = index
            .as_ref()
            .and_then(|db| db.read(&db.key(false, &source)));
        if cached.is_some() {
            reused += 1;
        } else {
            scanned += 1;
        }
        let lines: Vec<_> = source.split_inclusive('\n').collect();
        let mut path_counts = vec![0; terms.len()];
        for token in &path_words {
            if let Ok(j) = terms.binary_search(&token) {
                path_counts[j] += 1;
            }
        }
        for (i, chunk) in lines.chunks(BLOCK).enumerate() {
            let text = chunk.concat();
            let mut counts = path_counts.clone();
            let token_count = if let Some(passage) = cached.as_ref().and_then(|v| v.get(i)) {
                for (count, term) in counts.iter_mut().zip(&terms) {
                    *count += passage.frequencies.get(term.as_str()).copied().unwrap_or(0);
                }
                passage.len
            } else {
                let tokens = words(&text);
                for token in &tokens {
                    if let Ok(j) = terms.binary_search(&token) {
                        counts[j] += 1;
                    }
                }
                tokens.len()
            };
            let len = token_count + path_words.len();
            total_len += len;
            documents += 1;
            if counts.iter().any(|n| *n > 0) {
                for (j, n) in counts.iter().enumerate() {
                    df[j] += usize::from(*n > 0);
                }
                if text.len() <= MAX_EXCERPT {
                    candidates.push(Block {
                        path: path.to_owned(),
                        first: i * BLOCK + 1,
                        text,
                        counts,
                        len,
                    });
                }
            }
        }
        if enabled && cached.is_none() {
            warmup.retain(source);
        }
    }
    if std::env::var_os("ASTROGRAPH_INDEX_STATS").as_deref() == Some(std::ffi::OsStr::new("1")) {
        eprintln!("astrograph lexical scanned={scanned} reused={reused}");
    }
    let avg = total_len as f64 / documents.max(1) as f64;
    let mut ranked: Vec<_> = candidates
        .into_iter()
        .map(|b| {
            let mut score = 0.0;
            for (n, freq) in b.counts.iter().zip(&df) {
                if *n == 0 {
                    continue;
                }
                let idf =
                    (1.0 + (documents as f64 - *freq as f64 + 0.5) / (*freq as f64 + 0.5)).ln();
                let tf = *n as f64;
                score += idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * b.len as f64 / avg));
            }
            (score, b)
        })
        .collect();
    ranked.sort_by(|(a, x), (b, y)| {
        b.total_cmp(a)
            .then(x.path.cmp(&y.path))
            .then(x.first.cmp(&y.first))
    });
    let mut seen = BTreeSet::new();
    let mut hits = Vec::new();
    for (_, b) in ranked {
        if seen.contains(&b.path) {
            continue;
        }
        let Some(fresh) = read_source(root, &b.path) else {
            partial = true;
            continue;
        };
        let mut lines = fresh.split_inclusive('\n');
        let start: usize = lines.by_ref().take(b.first - 1).map(str::len).sum();
        let length: usize = lines.take(BLOCK).map(str::len).sum();
        let bytes = start..start + length;
        if fresh.get(bytes.clone()) != Some(b.text.as_str()) {
            partial = true;
            continue;
        }
        seen.insert(b.path.clone());
        hits.push(Hit {
            snapshot: None,
            path: b.path,
            first: b.first,
            last: b.first + b.text.lines().count() - 1,
            bytes,
            text: b.text,
        });
        if hits.len() == limit {
            break;
        }
    }
    Ok(SearchResult { hits, partial })
}

#[cfg(test)]
mod tests {
    use super::search;
    use std::{fs, io, path::PathBuf};

    struct FixtureDirectory(PathBuf);

    impl Drop for FixtureDirectory {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }

    #[test]
    fn reported_lines_reproduce_the_ranked_excerpt() -> io::Result<()> {
        let root = std::env::temp_dir().join(format!("astrograph-ranges-{}", std::process::id()));
        fs::create_dir(&root)?;
        let fixture = FixtureDirectory(root);
        let root = fixture.0.canonicalize()?;
        let path = root.join("sample.ts");
        for newline in ["\n", "\r\n"] {
            for final_terminator in ["", newline] {
                let lines: Vec<_> = (1..=29)
                    .map(|i| format!("// café 梨 🍐 needle{i}"))
                    .collect();
                let source = lines.join(newline) + final_terminator;
                fs::write(&path, &source)?;
                for line in [1, 12, 13, 24, 25, 29] {
                    let query = format!("needle{line}");
                    let hits = search(&root, &query, 1, None, &mut super::Warmup::default())?.hits;
                    assert_eq!(hits.len(), 1, "{query}");
                    let hit = &hits[0];
                    assert_eq!(hit.path, std::path::Path::new("sample.ts"));
                    assert!((1..=line).contains(&hit.first));
                    assert!((line..=lines.len()).contains(&hit.last));
                    let mut expected = lines[hit.first - 1..hit.last].join(newline);
                    if hit.last < lines.len() || !final_terminator.is_empty() {
                        expected.push_str(newline);
                    }
                    assert_eq!(hit.text.as_bytes(), expected.as_bytes(), "{query}");
                }
            }
        }
        Ok(())
    }
}
