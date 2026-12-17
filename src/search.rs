use crate::walker;
use globset::GlobMatcher;
use std::collections::{BTreeMap, BTreeSet};
use std::fs;
use std::io;
use std::path::{Component, Path, PathBuf};

#[cfg(test)]
use std::cell::Cell;

pub(crate) const MAX_EXCERPT: usize = 4096;
// Unlisted text formats can be selected with the caller's include glob.
const SOURCE_EXTENSIONS: &[&str] = &[
    "js", "jsx", "ts", "tsx", "mjs", "cjs", "mts", "cts", "vue", "svelte", "cs", "fs", "fsx", "vb",
    "razor", "cshtml", "rs", "py", "go", "java", "kt", "kts", "rb", "php", "swift", "c", "h",
    "cpp", "hpp", "zig",
];

const BLOCK: usize = 12;
const MAX_FILE: usize = 512 * 1024;

pub(crate) fn compile_include(pattern: &str) -> Result<GlobMatcher, globset::Error> {
    globset::GlobBuilder::new(pattern)
        .literal_separator(true)
        .build()
        .map(|glob| glob.compile_matcher())
}

// A glob replaces the default formats. Callers still enforce checkout and ignore rules.
pub(crate) fn matches_source_filter(path: &Path, include: Option<&GlobMatcher>) -> bool {
    match include {
        Some(pattern) => pattern.is_match(path),
        None => path
            .extension()
            .and_then(|ext| ext.to_str())
            .is_some_and(|ext| {
                SOURCE_EXTENSIONS
                    .iter()
                    .any(|value| ext.eq_ignore_ascii_case(value))
            }),
    }
}

#[cfg(test)]
thread_local! {
    static PYTHON_PARSE_COUNT: Cell<usize> = const { Cell::new(0) };
}

fn parse_python(source: &str) -> Option<tree_sitter::Tree> {
    #[cfg(test)]
    PYTHON_PARSE_COUNT.with(|count| count.set(count.get() + 1));
    crate::declarations::parse_python_syntax(source)
}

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

fn visible_relative_path(path: &Path) -> bool {
    !path.as_os_str().is_empty()
        && path
            .components()
            .all(|p| matches!(p, Component::Normal(s) if !s.to_string_lossy().starts_with('.')))
}

pub(crate) fn read_source(root: &Path, path: &Path) -> Option<String> {
    if !visible_relative_path(path) {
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
struct FilePostings {
    // Immutable per-content contributions to the live, filtered corpus.
    token_total: usize,
    passages: Vec<(std::ops::Range<usize>, usize)>,
    terms: BTreeMap<String, Vec<(usize, usize)>>,
}

impl FilePostings {
    fn build(source: &str) -> Self {
        let mut index = Self {
            token_total: 0,
            passages: Vec::new(),
            terms: BTreeMap::new(),
        };
        let mut offset = 0;
        let lines: Vec<_> = source.split_inclusive('\n').collect();
        for (id, chunk) in lines.chunks(BLOCK).enumerate() {
            let end = offset + chunk.iter().map(|line| line.len()).sum::<usize>();
            let tokens = words(&source[offset..end]);
            index.token_total += tokens.len();
            index.passages.push((offset..end, tokens.len()));
            for token in tokens {
                let postings = index.terms.entry(token).or_default();
                match postings.last_mut() {
                    Some((last, frequency)) if *last == id => *frequency += 1,
                    _ => postings.push((id, 1)),
                }
            }
            offset = end;
        }
        index
    }

    fn score_inputs(
        &self,
        terms: &[&String],
        path_counts: &[usize],
        df: &mut [usize],
    ) -> BTreeMap<usize, Vec<usize>> {
        let mut matches = BTreeMap::new();
        for (j, term) in terms.iter().enumerate() {
            let postings = self
                .terms
                .get(term.as_str())
                .map(Vec::as_slice)
                .unwrap_or_default();
            df[j] += if path_counts[j] > 0 {
                for id in 0..self.passages.len() {
                    matches.entry(id).or_insert_with(|| path_counts.to_vec());
                }
                self.passages.len()
            } else {
                postings.len()
            };
            for &(id, frequency) in postings {
                matches.entry(id).or_insert_with(|| path_counts.to_vec())[j] += frequency;
            }
        }
        matches
    }
}

pub(crate) enum PendingSource {
    Lexical(String),
    Declaration {
        source: String,
        syntax: crate::declarations::Dialect,
    },
    Extracted {
        source: String,
        syntax: crate::declarations::Dialect,
        records: crate::declarations::Declarations,
    },
}

#[derive(Default)]
struct WarmupBatch {
    rows: Vec<crate::index::PreparedRow>,
    bytes: usize,
}

impl WarmupBatch {
    fn flush(&mut self, write: &mut impl FnMut(&[crate::index::PreparedRow]) -> bool) -> bool {
        if !self.rows.is_empty() {
            if !write(&self.rows) {
                return false;
            }
            self.rows.clear();
            self.bytes = 0;
        }
        true
    }

    fn push(
        &mut self,
        row: crate::index::PreparedRow,
        write: &mut impl FnMut(&[crate::index::PreparedRow]) -> bool,
    ) -> bool {
        const LIMIT: usize = 512 * 1024;
        if !self.rows.is_empty() && self.bytes + row.len() > LIMIT && !self.flush(write) {
            return false;
        }
        self.bytes += row.len();
        self.rows.push(row);
        if self.rows.len() == 16 || self.bytes >= LIMIT {
            return self.flush(write);
        }
        true
    }
}

fn run_warmup_entries<T>(
    sources: impl IntoIterator<Item = T>,
    superseded: &mut impl FnMut() -> bool,
    mut process: impl FnMut(T, &mut dyn FnMut() -> bool) -> bool,
) -> bool {
    for (offset, entry) in sources.into_iter().enumerate() {
        if offset % 16 == 0 && superseded() {
            return false;
        }
        if !process(entry, superseded) {
            return false;
        }
    }
    true
}

#[cfg(test)]
mod warmup_batch_tests {
    use super::*;

    fn isolated_cache(test: &str, run: impl FnOnce(PathBuf)) {
        const CHILD: &str = "ASTROGRAPH_TEST_WARMUP_CHILD";
        if let Some(dir) = std::env::var_os(CHILD) {
            run(PathBuf::from(dir));
            return;
        }
        let dir = std::env::temp_dir().join(format!("astrograph-{test}-{}", std::process::id()));
        std::fs::create_dir(&dir).unwrap();
        let result = std::process::Command::new(std::env::current_exe().unwrap())
            .args([
                "--exact",
                &format!("search::warmup_batch_tests::{test}"),
                "--nocapture",
            ])
            .env(CHILD, &dir)
            .env("HOME", &dir)
            .env("ASTROGRAPH_NO_CACHE", "0")
            .env("ASTROGRAPH_CACHE_DIR", dir.join("cache"))
            .output()
            .unwrap();
        std::fs::remove_dir_all(&dir).unwrap();
        assert!(
            result.status.success() && String::from_utf8_lossy(&result.stdout).contains("1 passed"),
            "{}\n{}",
            String::from_utf8_lossy(&result.stdout),
            String::from_utf8_lossy(&result.stderr)
        );
    }

    #[test]
    fn lexical_worker_rolls_back_failed_group_and_recovers() {
        isolated_cache(
            "lexical_worker_rolls_back_failed_group_and_recovers",
            |dir| {
                let root = dir.join("root");
                std::fs::create_dir(&root).unwrap();
                crate::prepare_index::run(&root).unwrap();
                let generation = crate::repository_inventory::generation_with_root(&root)
                    .0
                    .unwrap();
                let index = crate::index::Index::lexical(&root, true, generation).unwrap();
                let sources: Vec<_> = (0..33)
                    .map(|i| format!("export const value{i} = {i};"))
                    .collect();
                let rejected = index.key(&sources[5]).to_hex().to_string();
                drop(index);
                let db = rusqlite::Connection::open(dir.join("cache/lexical-v1.sqlite3")).unwrap();
                db.execute_batch(&format!(
                    "CREATE TRIGGER reject_row BEFORE INSERT ON passages
                 WHEN NEW.key = X'{rejected}' BEGIN SELECT RAISE(FAIL, 'injected'); END;"
                ))
                .unwrap();
                let run = || {
                    let mut warmup = Warmup::default();
                    assert!(warmup.capture_generation(&root).is_some());
                    for source in &sources {
                        warmup.retain(source.len(), || PendingSource::Lexical(source.clone()));
                    }
                    warmup.after_flush(&root);
                    warmup.finish();
                };
                run();
                let count = || {
                    db.query_row("SELECT count(*) FROM passages", [], |row| {
                        row.get::<_, i64>(0)
                    })
                    .unwrap()
                };
                assert_eq!(
                    count(),
                    17,
                    "failed group must roll back while later groups continue"
                );
                db.execute_batch("DROP TRIGGER reject_row").unwrap();
                run();
                assert_eq!(count(), 33, "a later refill must recover the failed group");
            },
        );
    }

    #[test]
    fn reset_before_worker_write_and_sibling_control() {
        isolated_cache("reset_before_worker_write_and_sibling_control", |dir| {
            let cache = dir.join("cache");
            for lexical in [true, false] {
                let root = dir.join(if lexical { "lexical" } else { "declarations" });
                let sibling = dir.join(if lexical {
                    "lexical-sibling"
                } else {
                    "declarations-sibling"
                });
                std::fs::create_dir(&root).unwrap();
                std::fs::create_dir(&sibling).unwrap();
                assert_eq!(
                    crate::prepare_index::run(&root).unwrap()["inventory"],
                    "recorded"
                );
                assert_eq!(
                    crate::prepare_index::run(&sibling).unwrap()["inventory"],
                    "recorded"
                );
                let file = cache.join(if lexical {
                    "lexical-v1.sqlite3"
                } else {
                    "declarations-v1.sqlite3"
                });
                let table = if lexical { "passages" } else { "declarations" };
                let count = || -> i64 {
                    if !file.exists() {
                        return 0;
                    }
                    let db = rusqlite::Connection::open(&file).unwrap();
                    db.query_row(&format!("SELECT count(*) FROM {table}"), [], |row| {
                        row.get(0)
                    })
                    .unwrap()
                };
                let make = || {
                    let mut warmup = Warmup::default();
                    assert!(warmup.capture_generation(&root).is_some());
                    let source = "export function reset_example() { return 12345; }".to_owned();
                    warmup.retain(source.len(), || {
                        if lexical {
                            PendingSource::Lexical(source)
                        } else {
                            PendingSource::Declaration {
                                source,
                                syntax: crate::declarations::Dialect::from_path(Path::new(
                                    "example.ts",
                                ))
                                .unwrap(),
                            }
                        }
                    });
                    warmup
                };
                let before = count();
                let mut obsolete = make();
                assert_eq!(crate::repository_inventory::reset(&root)["status"], "reset");
                obsolete.after_flush(&root);
                obsolete.finish();
                assert_eq!(count(), before, "obsolete worker wrote rows");
                let mut current = make();
                assert_eq!(
                    crate::repository_inventory::reset(&sibling)["status"],
                    "reset"
                );
                current.after_flush(&root);
                current.finish();
                assert_eq!(count(), before + 1, "sibling reset cancelled the worker");
            }
        });
    }

    #[test]
    fn lexical_refill_stops_at_next_group_and_before_first_write() {
        use std::cell::Cell;
        for (reset_after, expected) in [(0, 0), (1, 16), (16, 16), (17, 32), (100, 40)] {
            let written = Cell::new(0);
            let complete =
                run_warmup_entries(0..40, &mut || written.get() >= reset_after, |_, _| {
                    written.set(written.get() + 1);
                    true
                });
            assert_eq!(written.get(), expected);
            assert_eq!(complete, reset_after == 100);
        }
    }

    #[test]
    fn cancellation_discards_tail_and_overflow() {
        let key = blake3::hash(b"row");
        let row = |size| crate::index::PreparedRow::new(key, &"x".repeat(size)).unwrap();
        let mut batch = WarmupBatch::default();
        assert!(batch.push(row(4), &mut |_| true));
        let mut attempts = 0;
        assert!(!batch.push(row(512 * 1024), &mut |_| {
            attempts += 1;
            false
        }));
        assert_eq!(attempts, 1);
        assert_eq!(batch.rows.len(), 1);
        assert!(!batch.flush(&mut |_| false));
        assert_eq!(batch.rows.len(), 1);
    }

    #[test]
    fn groups_bound_rows_and_serialized_bytes() {
        let key = blake3::hash(b"duplicate");
        let row = |size: usize| crate::index::PreparedRow::new(key, &"x".repeat(size - 2)).unwrap();
        let mut batch = WarmupBatch::default();
        let mut groups = Vec::new();
        let mut record = |rows: &[crate::index::PreparedRow]| {
            groups.push((rows.len(), rows.iter().map(|r| r.len()).sum::<usize>()));
            true
        };
        for _ in 0..17 {
            batch.push(row(2), &mut record);
        }
        batch.flush(&mut record);
        batch.push(row(512 * 1024 - 2), &mut record);
        batch.push(row(2), &mut record);
        batch.push(row(512 * 1024 + 1), &mut record);
        batch.push(row(3), &mut record);
        batch.flush(&mut record);
        batch.push(row(512 * 1024 - 1), &mut record);
        batch.push(row(2), &mut record);
        batch.flush(&mut record);
        assert_eq!(
            groups,
            vec![
                (16, 32),
                (1, 2),
                (2, 512 * 1024),
                (1, 512 * 1024 + 1),
                (1, 3),
                (1, 512 * 1024 - 1),
                (1, 2)
            ]
        );
    }
}

#[derive(Default)]
pub(crate) struct Warmup {
    sources: Vec<PendingSource>,
    bytes: usize,
    worker: Option<std::thread::JoinHandle<()>>,
    generation: Option<crate::repository_inventory::Generation>,
    captured_root: Option<crate::repository_inventory::PreparedRoot>,
}

impl Warmup {
    pub(crate) fn capture_generation(
        &mut self,
        root: &Path,
    ) -> Option<crate::repository_inventory::Generation> {
        if self.sources.is_empty() {
            (self.generation, self.captured_root) =
                crate::repository_inventory::generation_with_root(root);
        }
        self.generation
    }
    pub(crate) fn retain(&mut self, size: usize, source: impl FnOnce() -> PendingSource) {
        if self.generation.is_none()
            || self
                .worker
                .as_ref()
                .is_some_and(|worker| !worker.is_finished())
            || self.sources.len() >= 4096
            || self.bytes + size > 8 * 1024 * 1024
        {
            return;
        }
        self.bytes += size;
        self.sources.push(source());
    }

    pub(crate) fn after_flush(&mut self, root: &Path) {
        if self.sources.is_empty() {
            return;
        }
        let sources = std::mem::take(&mut self.sources);
        self.bytes = 0;
        let Some(generation) = self.generation.take() else {
            return;
        };
        let captured_root = self.captured_root.take();
        let root = root.to_owned();
        self.worker = std::thread::Builder::new()
            .name("index-warmup".into())
            .spawn(move || {
                // Check before opening a writable index, which can create its schema.
                let mut superseded = || {
                    captured_root.as_ref().is_some_and(|captured| {
                        crate::repository_inventory::superseded(captured, generation)
                    })
                };
                if superseded() {
                    return;
                }
                // Each flushed search has one mode and one bounded batch.
                let _writer;
                let index = match sources.first() {
                    Some(PendingSource::Lexical(_)) => {
                        crate::index::Index::lexical(&root, true, generation)
                    }
                    Some(PendingSource::Declaration { .. } | PendingSource::Extracted { .. }) => {
                        // A speculative batch must yield immediately to an active writer.
                        let Some(writer) =
                            crate::index::declaration_writer(&root, std::time::Duration::ZERO)
                        else {
                            return;
                        };
                        _writer = writer;
                        crate::index::Index::declarations(&root, true, generation)
                    }
                    None => return,
                };
                let Some(mut index) = index else { return };
                let mut batch = WarmupBatch::default();
                let mut slept_ms = 0;
                if !run_warmup_entries(sources, &mut superseded, |entry, superseded| {
                    let row = match entry {
                        PendingSource::Lexical(source) => {
                            let key = index.key(&source);
                            crate::index::PreparedRow::new(key, &FilePostings::build(&source))
                        }
                        PendingSource::Extracted {
                            source,
                            syntax,
                            records,
                        } => crate::index::PreparedRow::new(
                            index.declaration_key(syntax, &source),
                            &records,
                        ),
                        PendingSource::Declaration { source, syntax } => {
                            index.stage_warmup(&source, syntax)
                        }
                    };
                    if let Some(row) = row
                        && !batch.push(row, &mut |rows| {
                            if superseded() {
                                return false;
                            }
                            index.write_warmup_batch(rows, &mut slept_ms);
                            true
                        })
                    {
                        return false;
                    }
                    true
                }) {
                    return;
                }
                batch.flush(&mut |rows| {
                    if superseded() {
                        return false;
                    }
                    index.write_warmup_batch(rows, &mut slept_ms);
                    true
                });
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
    supporting: bool,
    len: usize,
}

pub(crate) struct Hit {
    // Exact query occurrences, separate from the surrounding excerpt window.
    // Kept internal so optional actions cannot change default source rows.
    pub matched: Vec<std::ops::Range<usize>>,
    pub snapshot: Option<std::sync::Arc<str>>,
    pub path: PathBuf,
    pub first: usize,
    pub last: usize,
    pub bytes: std::ops::Range<usize>,
    pub text: String,
}

pub(crate) struct SearchResult {
    // Owners for retained Python method hits, keyed by source identity and start byte.
    pub declaration_parents: BTreeMap<PathBuf, BTreeMap<usize, String>>,
    pub hits: Vec<Hit>,
    // Fuller lexical evidence keyed by its original position in the ranked results.
    pub preferred_excerpts: BTreeMap<usize, Hit>,
    pub partial: bool,
    pub occurrences_omitted: bool,
    // Observed exact declarations, including rows omitted by source or result limits.
    // Only an exhaustive scan may publish this as an exact match_count.
    pub declaration_matches: Option<usize>,
}

pub(crate) fn occurrences(
    root: &Path,
    query: &str,
    path: &Path,
    limit: usize,
) -> io::Result<SearchResult> {
    if !visible_relative_path(path) || !matches_source_filter(path, None) {
        return Err(io::Error::new(
            io::ErrorKind::InvalidInput,
            "invalid scoped source path",
        ));
    }
    if !walker::discover(root)?.iter().any(|p| p == path) {
        return Err(io::Error::new(
            io::ErrorKind::NotFound,
            "scoped source is not eligible",
        ));
    }
    let Some(source) = read_source(root, path) else {
        return Ok(SearchResult {
            declaration_parents: Default::default(),
            hits: Vec::new(),
            preferred_excerpts: Default::default(),
            partial: true,
            declaration_matches: None,
            occurrences_omitted: false,
        });
    };
    let mut offsets = vec![0];
    let mut end = 0;
    for line in source.split_inclusive('\n') {
        end += line.len();
        offsets.push(end);
    }
    let mut hits = Vec::new();
    let mut occurrences_omitted = false;
    for (line, bounds) in offsets.windows(2).enumerate() {
        if !source[bounds[0]..bounds[1]].contains(query) {
            continue;
        }
        let first = line.saturating_sub(6);
        let last = (line + 7).min(offsets.len() - 1);
        let bytes = offsets[first]..offsets[last];
        if hits.len() == limit {
            occurrences_omitted = true;
            break;
        }
        if bytes.len() > MAX_EXCERPT {
            occurrences_omitted = true;
            continue;
        }
        hits.push(Hit {
            matched: source[bounds[0]..bounds[1]]
                .match_indices(query)
                .map(|(offset, text)| bounds[0] + offset..bounds[0] + offset + text.len())
                .collect(),
            snapshot: None,
            path: path.to_owned(),
            first: first + 1,
            last,
            text: source[bytes.clone()].to_owned(),
            bytes,
        });
    }
    Ok(SearchResult {
        declaration_parents: Default::default(),
        hits,
        preferred_excerpts: Default::default(),
        partial: false,
        declaration_matches: None,
        occurrences_omitted,
    })
}

// A lexical cue for a named definition. It only chooses the excerpt to show;
// the result remains a lexical hit rather than a verified semantic binding.
fn defines_name(line: &str, query: &str) -> bool {
    let mut fields = line.split_whitespace();
    let kind = fields.find(|field| !matches!(*field, "async" | "export" | "default" | "pub"));
    matches!(kind, Some("def" | "class" | "fn" | "function" | "func"))
        && fields.next().is_some_and(|field| {
            let name = field
                .split(|c: char| !c.is_alphanumeric() && c != '_')
                .next();
            name.is_some_and(|name| name.eq_ignore_ascii_case(query))
        })
}

// Keep the contiguous, indented implementation, including a dedented signature
// terminator or closing brace. Stop on a whole line at the existing byte cap.
fn definition_window(source: &str) -> usize {
    let mut lines = source.split_inclusive('\n');
    let Some(header) = lines.next() else { return 0 };
    let indent = |line: &str| line.len() - line.trim_start_matches([' ', '\t']).len();
    let depth = indent(header);
    let mut in_signature = !header.trim_end().ends_with(['{', '}', ':', ';']);
    let mut offset = header.len();
    let mut end = offset;
    for line in lines {
        let trimmed = line.trim();
        let signature_continuation = in_signature
            && (trimmed.starts_with('{') || trimmed.split_whitespace().next() == Some("where"));
        if offset + line.len() > MAX_EXCERPT
            || (!trimmed.is_empty()
                && indent(line) <= depth
                && !trimmed.starts_with([')', '}'])
                && !signature_continuation)
        {
            break;
        }
        if trimmed.starts_with('{') || trimmed.ends_with(['{', ':']) {
            in_signature = false;
        }
        offset += line.len();
        if !trimmed.is_empty() {
            end = offset;
        }
        if indent(line) <= depth && trimmed.starts_with('}') {
            break;
        }
    }
    end
}

// Parse the fresh file only after ranking selects a Python passage. The
// original passage remains the fallback for incomplete or oversized evidence.
#[cfg(test)]
fn enclosing_python_function(
    source: &str,
    start: usize,
    line_limit: usize,
    byte_limit: usize,
    terms: &[&String],
) -> Option<(usize, std::ops::Range<usize>)> {
    let syntax = parse_python(source)?;
    enclosing_python_function_with_tree(source, &syntax, start, line_limit, byte_limit, terms)
}

fn enclosing_python_function_with_tree(
    source: &str,
    syntax: &tree_sitter::Tree,
    start: usize,
    line_limit: usize,
    byte_limit: usize,
    terms: &[&String],
) -> Option<(usize, std::ops::Range<usize>)> {
    let line = source[start..].split('\n').next()?;
    let content = line.trim_start();
    let anchor = start + line.len() - content.len();
    let width = content.chars().next()?.len_utf8();

    let root = syntax.root_node();
    if root.has_error() {
        return None;
    }
    let mut node = root.named_descendant_for_byte_range(anchor, anchor + width)?;
    while node.kind() != "function_definition" {
        node = node.parent()?;
    }
    let first = node.start_byte() - node.start_position().column;
    if first >= start {
        return None;
    }
    let node_end = node.end_byte();
    let end = node_end
        + source[node_end..]
            .split_inclusive('\n')
            .next()
            .map_or(0, str::len);
    let excerpt = &source[first..end];
    if excerpt.len() > byte_limit
        || excerpt.lines().count() > line_limit
        || !words(excerpt)
            .iter()
            .any(|term| terms.binary_search(&term).is_ok())
    {
        return None;
    }
    Some((
        source[first..start].bytes().filter(|&b| b == b'\n').count(),
        first..end,
    ))
}

fn preserves_matched_terms(original: &str, replacement: &str, terms: &[&String]) -> bool {
    let original = words(original);
    let replacement = words(replacement);
    terms
        .iter()
        .all(|term| !original.contains(term) || replacement.contains(term))
}

// A literal title in the ranked passage connects an explicit test query to the
// inline body that supplies its assertions.
fn matched_test_assertions(
    source: &str,
    path: &Path,
    original: std::ops::Range<usize>,
    terms: &[&String],
) -> Option<std::ops::Range<usize>> {
    if !terms
        .iter()
        .any(|term| matches!(term.as_str(), "test" | "tests"))
    {
        return None;
    }
    let syntax = crate::declarations::Dialect::from_lexical_path(path)?;
    let tree = crate::declarations::parse_javascript(source, syntax)?;
    if tree.root_node().has_error() {
        return None;
    }
    let mut pending = vec![tree.root_node()];
    let mut best_score = 0;
    let mut best_body = None;
    while let Some(node) = pending.pop() {
        if node.start_byte() >= original.end || node.end_byte() <= original.start {
            continue;
        }
        if node.kind() == "call_expression"
            && let Some(function) = node.child_by_field_name("function")
            && matches!(source.get(function.byte_range()), Some("it" | "test"))
            && let Some(arguments) = node.child_by_field_name("arguments")
            && let Some(title) = arguments.named_child(0)
            && title.kind() == "string"
            && original.start <= title.start_byte()
            && title.end_byte() <= original.end
        {
            let title_terms: BTreeSet<_> = words(&source[title.byte_range()]).into_iter().collect();
            let score = terms
                .iter()
                .filter(|term| {
                    !matches!(term.as_str(), "test" | "tests")
                        && title_terms.contains(term.as_str())
                })
                .count();
            if score > best_score {
                best_score = score;
                best_body = arguments.named_child(1).and_then(inline_test_body);
            } else if score == best_score {
                best_body = None;
            }
        }
        let mut cursor = node.walk();
        pending.extend(node.named_children(&mut cursor));
    }
    let body = best_body?;
    let mut cursor = body.walk();
    let mut statements = body
        .named_children(&mut cursor)
        .filter(|node| node.kind() != "comment");
    let mut assertions = statements
        .by_ref()
        .map(|node| (node, assertion_kind(node, source)));
    let (first, kind) = assertions.find_map(|(node, kind)| kind.map(|kind| (node, kind)))?;
    let mut selected_last = first;
    let mut candidate_last = first;
    let mut selected = kind == AssertionKind::Poll;
    for (node, kind) in assertions {
        // Unrecognized code later in the callback may check another outcome.
        let kind = kind?;
        candidate_last = node;
        if !selected {
            selected_last = node;
            if kind == AssertionKind::Poll {
                selected = true;
            }
        }
    }
    // Validate the complete contiguous candidate run, including later polls,
    // so unsupported ownership still falls back. Selection itself stops at
    // the first polling callback: later polls may assert another outcome.
    if !complete_assertion_span(body, source, first.start_byte()..candidate_last.end_byte()) {
        return None;
    }
    let line_start = source[..first.start_byte()]
        .rfind('\n')
        .map_or(0, |i| i + 1);
    let mut start = first.start_byte();
    if source[line_start..start].trim().is_empty() {
        start = line_start;
    }
    let mut end = selected_last.end_byte();
    if let Some(newline) = source[end..].find('\n')
        && source[end..end + newline].trim().is_empty()
    {
        end += newline + 1;
    }
    let range = start..end;
    (range.len() <= original.len() && source[range.clone()].lines().count() <= BLOCK)
        .then_some(range)
}

// A single excerpt cannot safely represent a body with additional assertion
// syntax elsewhere, or include a nested test registered inside a matcher.
fn complete_assertion_span(
    body: tree_sitter::Node<'_>,
    source: &str,
    range: std::ops::Range<usize>,
) -> bool {
    let mut pending = vec![body];
    while let Some(node) = pending.pop() {
        if node.kind() == "call_expression"
            && let Some(target) = node.child_by_field_name("function")
        {
            let inside = range.start <= node.start_byte() && node.end_byte() <= range.end;
            if violates_assertion_scope(target, source, inside) {
                return false;
            }
        }
        let mut cursor = node.walk();
        pending.extend(node.named_children(&mut cursor));
    }
    true
}

fn violates_assertion_scope(mut target: tree_sitter::Node<'_>, source: &str, inside: bool) -> bool {
    let disallowed: &[&str] = if inside {
        &["test", "it"]
    } else {
        &["expect", "assert"]
    };
    loop {
        let next = match target.kind() {
            "member_expression" | "subscript_expression" => {
                let property = target.child_by_field_name("property");
                let index = target
                    .child_by_field_name("index")
                    .filter(|node| node.kind() == "string");
                if property.is_some_and(|node| disallowed.contains(&&source[node.byte_range()]))
                    || index.is_some_and(|node| {
                        crate::declarations::module_specifier(&source[node.byte_range()])
                            .is_some_and(|name| disallowed.contains(&name.as_ref()))
                    })
                {
                    return true;
                }
                target.child_by_field_name("object")
            }
            "parenthesized_expression"
            | "non_null_expression"
            | "as_expression"
            | "satisfies_expression" => target.named_child(0),
            "instantiation_expression" => target
                .child_by_field_name("function")
                .or_else(|| target.named_child(0)),
            "type_assertion" | "sequence_expression" => {
                target.named_child(target.named_child_count().saturating_sub(1) as u32)
            }
            _ => return disallowed.contains(&&source[target.byte_range()]),
        };
        let Some(next) = next else { return false };
        target = next;
    }
}

fn inline_test_body(callback: tree_sitter::Node<'_>) -> Option<tree_sitter::Node<'_>> {
    if !matches!(callback.kind(), "arrow_function" | "function_expression") {
        return None;
    }
    callback
        .child_by_field_name("body")
        .filter(|body| body.kind() == "statement_block")
}

fn expression_statement(statement: tree_sitter::Node<'_>) -> Option<tree_sitter::Node<'_>> {
    (statement.kind() == "expression_statement")
        .then(|| statement.named_child(0))
        .flatten()
}

fn matcher_call(mut expression: tree_sitter::Node<'_>, source: &str) -> bool {
    if expression.kind() == "await_expression" {
        let Some(inner) = expression.named_child(0) else {
            return false;
        };
        expression = inner;
    }
    let Some(mut callee) = expression.child_by_field_name("function") else {
        return false;
    };
    if expression.kind() != "call_expression" || callee.kind() != "member_expression" {
        return false;
    }
    while callee.kind() == "member_expression" {
        let Some(object) = callee.child_by_field_name("object") else {
            return false;
        };
        callee = object;
    }
    callee.kind() == "call_expression"
        && callee
            .child_by_field_name("function")
            .is_some_and(|target| source.get(target.byte_range()) == Some("expect"))
}

#[derive(PartialEq, Eq)]
enum AssertionKind {
    Direct,
    Poll,
}

fn assertion_kind(statement: tree_sitter::Node<'_>, source: &str) -> Option<AssertionKind> {
    let expression = expression_statement(statement)?;
    if matcher_call(expression, source) {
        return Some(AssertionKind::Direct);
    }
    // An awaited waitFor contributes its own assertions when its inline body
    // contains only matchers. A nested test or unrelated callback stays outside.
    if expression.kind() != "await_expression" {
        return None;
    }
    let call = expression.named_child(0)?;
    let function = call.child_by_field_name("function")?;
    if call.kind() != "call_expression" || source.get(function.byte_range()) != Some("waitFor") {
        return None;
    }
    let body = call
        .child_by_field_name("arguments")?
        .named_child(0)
        .and_then(inline_test_body)?;
    let mut cursor = body.walk();
    let mut inner = body
        .named_children(&mut cursor)
        .filter(|node| node.kind() != "comment")
        .peekable();
    (inner.peek().is_some()
        && inner.all(|node| {
            expression_statement(node).is_some_and(|expression| matcher_call(expression, source))
        }))
    .then_some(AssertionKind::Poll)
}

// Evidence selection is deliberately separate from file scoring. A replacement
// must fit the ranked passage's byte cap and improve distinct query coverage,
// or complete an overlapping Python condition without losing matched terms.
// Other ties retain the passage; alternate ties prefer fewer lines, then source order.
#[cfg(test)]
fn evidence_window(
    source: &str,
    path: &Path,
    original: std::ops::Range<usize>,
    terms: &[&String],
    query: &str,
) -> Option<std::ops::Range<usize>> {
    let syntax = path
        .extension()
        .is_some_and(|ext| ext.eq_ignore_ascii_case("py"))
        .then(|| parse_python(source))
        .flatten();
    evidence_window_with_tree(source, path, original, terms, query, syntax.as_ref())
}

fn evidence_window_with_tree(
    source: &str,
    path: &Path,
    original: std::ops::Range<usize>,
    terms: &[&String],
    query: &str,
    python_syntax: Option<&tree_sitter::Tree>,
) -> Option<std::ops::Range<usize>> {
    let offsets: Vec<_> = std::iter::once(0)
        .chain(source.match_indices('\n').map(|(i, _)| i + 1))
        .chain(std::iter::once(source.len()))
        .collect();
    let coverage = |text: &str| -> BTreeSet<usize> {
        words(text)
            .iter()
            .filter_map(|word| terms.binary_search(&word).ok())
            .collect()
    };
    let mut best = None;
    let mut best_score = coverage(&source[original.clone()]).len();
    let baseline_score = best_score;
    let mut best_lines = usize::MAX;
    let mut consider = |range: std::ops::Range<usize>, score: usize, completes_branch: bool| {
        let lines = source[range.clone()].lines().count();
        if range.len() <= original.len()
            && lines <= BLOCK
            && (score > baseline_score
                || (score == baseline_score
                    && range.start < original.end
                    && original.start < range.end
                    && (completes_branch || original.end < range.end)))
            && (score > best_score || (score == best_score && lines < best_lines))
        {
            best_lines = lines;
            best_score = score;
            best = Some(range);
        }
    };
    if path
        .extension()
        .is_some_and(|ext| ext.eq_ignore_ascii_case("py"))
    {
        let syntax = python_syntax?;
        if syntax.root_node().has_error() {
            return None;
        }
        let mut pending = vec![syntax.root_node()];
        while let Some(node) = pending.pop() {
            if matches!(node.kind(), "if_statement" | "while_statement")
                && let Some(condition) = node.child_by_field_name("condition")
            {
                // Keep the iteration binding when this is the loop's first
                // statement: the condition alone can leave its operands unclear.
                let owner = node
                    .parent()
                    .filter(|body| body.kind() == "block" && body.named_child(0) == Some(node))
                    .and_then(|body| body.parent())
                    .filter(|parent| matches!(parent.kind(), "for_statement" | "while_statement"));
                let first = offsets[owner.unwrap_or(node).start_position().row];
                let end = offsets[condition.end_position().row + 1];
                let condition_range = first..end;
                if preserves_matched_terms(
                    &source[original.clone()],
                    &source[condition_range.clone()],
                    terms,
                ) {
                    let score = coverage(&source[condition_range.clone()]).len();
                    consider(condition_range, score, false);
                }
                // A short branch can explain an overlapping action without
                // widening the ranked file or admitting a partial body. Only
                // one immediate statement is eligible; its syntax node gives
                // us the complete multiline source range.
                let action = node
                    .child_by_field_name(if node.kind() == "if_statement" {
                        "consequence"
                    } else {
                        "body"
                    })
                    .filter(|body| body.named_child_count() == 1)
                    .and_then(|body| body.named_child(0))
                    .filter(|statement| {
                        matches!(
                            statement.kind(),
                            "expression_statement"
                                | "return_statement"
                                | "raise_statement"
                                | "break_statement"
                                | "continue_statement"
                        )
                    });
                if let Some(action) = action
                    && !query.contains(['=', '\'', '"'])
                    && action.start_byte() > condition.end_byte()
                    && action.start_byte() < original.end
                    && original.start < action.end_byte()
                {
                    let range = first..offsets[action.end_position().row + 1];
                    let excerpt = &source[range.clone()];
                    if (range.start < original.start || original.end < range.end)
                        && excerpt.lines().count() <= source[original.clone()].lines().count()
                        && preserves_matched_terms(&source[original.clone()], excerpt, terms)
                    {
                        consider(range, coverage(excerpt).len(), true);
                    }
                }
            }
            // Reverse pushes retain source-order tie breaking.
            pending.extend(
                (0..node.named_child_count())
                    .rev()
                    .filter_map(|i| node.named_child(i as u32)),
            );
        }
    } else {
        let syntax = crate::declarations::Dialect::from_lexical_path(path)?;
        let comments = crate::declarations::javascript_comment_spans(source, syntax)?;
        // Comment spans come from the parser, so delimiters in strings and
        // templates cannot hide code. Keep the original bytes for the result.
        let mut code = source.as_bytes().to_vec();
        for comment in comments {
            for byte in &mut code[comment] {
                if *byte != b'\n' {
                    *byte = b' ';
                }
            }
        }
        let code = std::str::from_utf8(&code).ok()?;
        let line_terms: Vec<_> = offsets
            .windows(2)
            .map(|pair| coverage(&code[pair[0]..pair[1]]))
            .collect();
        let baseline = coverage(&code[original.clone()]).len();
        // Recreate the comparison with code-only baseline coverage.
        best_score = baseline;
        let mut selected_lines = usize::MAX;
        for first in 0..line_terms.len() {
            if line_terms[first].is_empty() {
                continue;
            }
            let mut found = BTreeSet::new();
            for last in first..(first + BLOCK).min(line_terms.len()) {
                found.extend(line_terms[last].iter().copied());
                if line_terms[last].is_empty() {
                    continue;
                }
                let range = offsets[first]..offsets[last + 1];
                let lines = last + 1 - first;
                if range.len() <= original.len()
                    && found.len() > baseline
                    && (found.len() > best_score
                        || (found.len() == best_score && lines < selected_lines))
                {
                    best_score = found.len();
                    selected_lines = lines;
                    best = Some(range);
                }
            }
        }
        if let Some(range) = &mut best {
            // Include adjacent implementation context rather than isolating a
            // term-dense call from the state updates that precede it. Comments,
            // blank lines and closing blocks delimit this bounded context.
            let mut first = offsets.partition_point(|&offset| offset < range.start);
            let mut last = offsets.partition_point(|&offset| offset < range.end);
            let context = |line: usize| {
                let text = code[offsets[line]..offsets[line + 1]].trim();
                !text.is_empty() && !text.starts_with('}')
            };
            while first > 0
                && last - first < BLOCK
                && context(first - 1)
                && range.end - offsets[first - 1] <= original.len()
            {
                first -= 1;
                range.start = offsets[first];
            }
            while last + 1 < offsets.len()
                && last - first < BLOCK
                && context(last)
                && offsets[last + 1] - range.start <= original.len()
            {
                last += 1;
                range.end = offsets[last];
            }
        }
    }
    best
}

fn typescript_overload_implementation(
    source: &str,
    path: &Path,
    anchor: usize,
    query: &str,
) -> Option<std::ops::Range<usize>> {
    let syntax = crate::declarations::source_type(path)?;
    let tree = crate::declarations::parse_typescript_syntax(source, syntax)?;
    let text = source.get(anchor..)?;
    let first = anchor + text.len() - text.trim_start_matches([' ', '\t']).len();
    let mut statement = tree
        .root_node()
        .named_descendant_for_byte_range(first, first + 1)?;
    while !matches!(statement.kind(), "export_statement" | "function_signature") {
        statement = statement.parent()?;
    }
    if statement
        .parent()
        .is_some_and(|node| node.kind() == "export_statement")
    {
        statement = statement.parent()?;
    }
    fn declaration(node: tree_sitter::Node<'_>) -> Option<tree_sitter::Node<'_>> {
        if node.kind() == "export_statement" {
            node.child_by_field_name("declaration")
        } else {
            Some(node)
        }
    }
    let has_name = |node: tree_sitter::Node<'_>| {
        node.child_by_field_name("name")
            .is_some_and(|name| source.get(name.byte_range()) == Some(query))
    };
    let signature = declaration(statement)?;
    if signature.kind() != "function_signature" || signature.has_error() || !has_name(signature) {
        return None;
    }
    let declaration_scope = statement.parent()?;
    let matching_implementations = declaration_scope
        .named_children(&mut declaration_scope.walk())
        .filter_map(declaration)
        .filter(|node| node.kind() == "function_declaration" && has_name(*node))
        .count();
    if matching_implementations != 1 {
        return None;
    }
    let exported = statement.kind() == "export_statement";
    while let Some(next) = statement.next_named_sibling() {
        if (next.kind() == "export_statement") != exported {
            break;
        }
        let function = declaration(next)?;
        if function.has_error() || !has_name(function) {
            break;
        }
        match function.kind() {
            "function_signature" => statement = next,
            "function_declaration" if function.child_by_field_name("body").is_some() => {
                let start = source[..next.start_byte()]
                    .rfind('\n')
                    .map_or(0, |offset| offset + 1);
                let end = source[next.end_byte()..]
                    .find('\n')
                    .map_or(source.len(), |offset| next.end_byte() + offset + 1);
                if end - start > MAX_EXCERPT || end - anchor > MAX_EXCERPT {
                    return None;
                }
                crate::declarations::parse_javascript(source.get(anchor..end)?, syntax)?;
                return Some(start..end);
            }
            _ => break,
        }
    }
    None
}

// Ignore formatting at delimiters that cannot join two JavaScript tokens.
// Preserve other separators, including those between keywords and identifiers.
fn call_prefix_chars(text: &str) -> impl Iterator<Item = char> {
    let delimiter = |c: char| matches!(c, '(' | ')' | '[' | ']' | ',');
    text.split_ascii_whitespace()
        .scan(None::<char>, move |previous, word| {
            let separator = previous.is_some_and(|c| !delimiter(c) && !word.starts_with(delimiter));
            *previous = word.chars().next_back();
            Some(separator.then_some(' ').into_iter().chain(word.chars()))
        })
        .flatten()
}

fn matches_call_prefix(source: &str, query: &str) -> bool {
    let identifier = |c: char| c.is_alphanumeric() || matches!(c, '_' | '$') || !c.is_ascii();
    let mut actual = call_prefix_chars(source);
    let mut last = None;
    for expected in call_prefix_chars(query) {
        if actual.next() != Some(expected) {
            return false;
        }
        last = Some(expected);
    }
    !last.zip(actual.next()).is_some_and(|(before, after)| {
        (identifier(before) && identifier(after)) || (before == '?' && after == '.')
    })
}

fn complete_overlapping_call(
    source: &str,
    path: &Path,
    original: std::ops::Range<usize>,
    query: &str,
) -> Option<std::ops::Range<usize>> {
    let (callee, _) = query.trim().split_once('(')?;
    if callee.is_empty()
        || !callee.split('.').all(|segment| {
            !segment.is_empty()
                && segment
                    .chars()
                    .all(|c| c.is_alphanumeric() || matches!(c, '_' | '$'))
        })
        || !query
            .chars()
            .all(|c| c.is_ascii_whitespace() || c.is_alphanumeric() || "()[]_$.,?".contains(c))
    {
        return None;
    }
    let syntax = crate::declarations::Dialect::from_path(path)?;
    let tree = crate::declarations::parse_javascript(source, syntax)?;
    let mut cursor = tree.walk();
    let mut matching = None;
    loop {
        let node = cursor.node();
        let range = node.byte_range();
        let overlaps = range.start < original.end && original.start < range.end;
        let matches_call = overlaps
            && node.kind() == "call_expression"
            && node
                .child_by_field_name("function")
                .is_some_and(|node| source[node.byte_range()].trim() == callee)
            && matches_call_prefix(&source[range.clone()], query);
        if matches_call {
            if matching.is_some() {
                return None;
            }
            matching = Some(range);
        }
        if overlaps && cursor.goto_first_child() {
            continue;
        }
        while !cursor.goto_next_sibling() {
            if !cursor.goto_parent() {
                let range = matching?;
                if original.start <= range.start && range.end <= original.end {
                    return None;
                }
                let span = source[..range.start]
                    .rfind('\n')
                    .map_or(0, |offset| offset + 1)
                    ..source[range.end..]
                        .find('\n')
                        .map_or(source.len(), |offset| range.end + offset + 1);
                return (span.len() <= original.len()
                    && source[span.clone()].lines().count() <= BLOCK)
                    .then_some(span);
            }
        }
    }
}

pub(crate) fn search(
    root: &Path,
    query: &str,
    limit: usize,
    include: Option<&GlobMatcher>,
    warmup: &mut Warmup,
) -> io::Result<SearchResult> {
    let generation = warmup.capture_generation(root);
    let diagnostics =
        std::env::var_os("ASTROGRAPH_INDEX_STATS").as_deref() == Some(std::ffi::OsStr::new("1"));
    let started = diagnostics.then(std::time::Instant::now);
    let mut read_time = std::time::Duration::ZERO;
    let mut hash_time = std::time::Duration::ZERO;
    let mut lookup_time = std::time::Duration::ZERO;
    let mut source_bytes = 0usize;
    let enabled = crate::index::enabled();
    let index = generation.and_then(|scope| crate::index::Index::lexical(root, false, scope));
    let mut reused = 0usize;
    let mut scanned = 0usize;
    let mut partial = false;
    let terms: BTreeSet<_> = words(query).into_iter().collect();
    let role_words = [
        "test",
        "tests",
        "spec",
        "specs",
        "docs",
        "examples",
        "example",
        "benchmarks",
    ];
    let prefer_implementation =
        include.is_none() && !terms.iter().any(|term| role_words.contains(&term.as_str()));
    let terms: Vec<_> = terms.iter().collect();
    let mut candidates = Vec::new();
    let mut df = vec![0; terms.len()];
    let mut documents = 0_usize;
    let mut total_len = 0_usize;
    let walk_started = diagnostics.then(std::time::Instant::now);
    let paths = walker::discover(root)?;
    let walk_time = walk_started.map(|t| t.elapsed()).unwrap_or_default();
    for name in paths {
        let path = name.as_path();
        if path.to_str().is_none() {
            partial = true;
            continue;
        }
        if !matches_source_filter(path, include) {
            continue;
        }
        let read_started = diagnostics.then(std::time::Instant::now);
        let source = read_source(root, path);
        read_time += read_started.map(|t| t.elapsed()).unwrap_or_default();
        let Some(source) = source else {
            partial = true;
            continue;
        };
        source_bytes += source.len();
        let path_words = words(&path.to_string_lossy());
        let supporting = prefer_implementation
            && path_words
                .iter()
                .any(|word| role_words.contains(&word.as_str()));
        let cached: Option<FilePostings> = index.as_ref().and_then(|db| {
            let hash_started = diagnostics.then(std::time::Instant::now);
            let key = db.key(&source);
            hash_time += hash_started.map(|t| t.elapsed()).unwrap_or_default();
            let lookup_started = diagnostics.then(std::time::Instant::now);
            let records = db.read(&key);
            lookup_time += lookup_started.map(|t| t.elapsed()).unwrap_or_default();
            records
        });
        let mut path_counts = vec![0; terms.len()];
        for token in &path_words {
            if let Ok(j) = terms.binary_search(&token) {
                path_counts[j] += 1;
            }
        }
        if let Some(cached) = cached {
            reused += 1;
            documents += cached.passages.len();
            total_len += cached.token_total + cached.passages.len() * path_words.len();
            for (id, counts) in cached.score_inputs(&terms, &path_counts, &mut df) {
                let (span, token_len) = &cached.passages[id];
                if span.len() <= MAX_EXCERPT {
                    candidates.push(Block {
                        path: path.to_owned(),
                        first: id * BLOCK + 1,
                        text: source[span.clone()].to_owned(),
                        counts,
                        supporting,
                        len: token_len + path_words.len(),
                    });
                }
            }
            continue;
        }
        scanned += 1;
        let lines: Vec<_> = source.split_inclusive('\n').collect();
        for (i, chunk) in lines.chunks(BLOCK).enumerate() {
            let text = chunk.concat();
            let mut counts = path_counts.clone();
            let tokens = words(&text);
            let token_count = tokens.len();
            for token in &tokens {
                if let Ok(j) = terms.binary_search(&token) {
                    counts[j] += 1;
                }
            }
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
                        supporting,
                        len,
                    });
                }
            }
        }
        if enabled {
            warmup.retain(source.len(), || PendingSource::Lexical(source));
        }
    }
    if let Some(started) = started {
        eprintln!("astrograph lexical scanned={scanned} reused={reused}");
        eprintln!(
            "astrograph lexical_foreground bytes={source_bytes} walk_us={} read_us={} hash_us={} lookup_decode_us={} pre_rank_us={}",
            walk_time.as_micros(),
            read_time.as_micros(),
            hash_time.as_micros(),
            lookup_time.as_micros(),
            started.elapsed().as_micros()
        );
    }
    let avg = total_len as f64 / documents.max(1) as f64;
    let prefer_exact_expression = query.contains(['.', '(', '[']);
    let identifier_query = include.is_none()
        && !query.is_empty()
        && query.chars().all(|c| c.is_alphanumeric() || c == '_');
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
            if b.supporting {
                score *= 0.5;
            }
            let exact = prefer_exact_expression && b.text.contains(query);
            let definition_line = if identifier_query && !b.supporting {
                b.text.lines().position(|line| defines_name(line, query))
            } else {
                None
            };
            (exact, definition_line, score, b)
        })
        .collect();
    ranked.sort_by(|(exact_a, def_a, a, x), (exact_b, def_b, b, y)| {
        exact_b
            .cmp(exact_a)
            .then_with(|| def_b.is_some().cmp(&def_a.is_some()))
            .then_with(|| b.total_cmp(a))
            .then(x.path.cmp(&y.path))
            .then(x.first.cmp(&y.first))
    });
    let mut seen = BTreeSet::new();
    let mut hits = Vec::new();
    let mut preferred_excerpts = BTreeMap::new();
    for (_, definition_line, _, mut b) in ranked {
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
        let mut bytes = start..start + length;
        if fresh.get(bytes.clone()) != Some(b.text.as_str()) {
            partial = true;
            continue;
        }
        let preferred;
        if let Some(line) = definition_line {
            let offset = b
                .text
                .split_inclusive('\n')
                .take(line)
                .map(str::len)
                .sum::<usize>();
            b.first += line;
            bytes.start += offset;
            preferred = typescript_overload_implementation(&fresh, &b.path, bytes.start, query);
            bytes.end = bytes.start + definition_window(&fresh[bytes.start..]);
            b.text = fresh[bytes.clone()].to_owned();
        } else {
            preferred = (prefer_exact_expression && !b.supporting)
                .then(|| complete_overlapping_call(&fresh, &b.path, bytes.clone(), query))
                .flatten()
                .filter(|range| preserves_matched_terms(&b.text, &fresh[range.clone()], &terms));
            let python_syntax = (prefer_implementation
                && !prefer_exact_expression
                && !b.supporting
                && b.path
                    .extension()
                    .is_some_and(|ext| ext.eq_ignore_ascii_case("py")))
            .then(|| parse_python(&fresh));
            if let Some((back, range)) =
                python_syntax
                    .as_ref()
                    .and_then(Option::as_ref)
                    .and_then(|syntax| {
                        enclosing_python_function_with_tree(
                            &fresh,
                            syntax,
                            start,
                            b.text.lines().count(),
                            b.text.len(),
                            &terms,
                        )
                    })
                && preserves_matched_terms(&b.text, &fresh[range.clone()], &terms)
            {
                b.first -= back;
                bytes = range;
                b.text = fresh[bytes.clone()].to_owned();
            }
            if definition_line.is_none()
                && !prefer_exact_expression
                && let Some(range) = matched_test_assertions(&fresh, &b.path, bytes.clone(), &terms)
            {
                b.first = 1 + fresh[..range.start].bytes().filter(|&b| b == b'\n').count();
                b.text = fresh[range.clone()].to_owned();
                bytes = range;
            } else if definition_line.is_none()
                && prefer_implementation
                && !prefer_exact_expression
                && !b.supporting
                && let Some(range) = evidence_window_with_tree(
                    &fresh,
                    &b.path,
                    bytes.clone(),
                    &terms,
                    query,
                    python_syntax.as_ref().and_then(Option::as_ref),
                )
            {
                b.first = 1 + fresh[..range.start].bytes().filter(|&b| b == b'\n').count();
                b.text = fresh[range.clone()].to_owned();
                bytes = range;
            }
        }
        if let Some(range) = preferred {
            let first = 1 + fresh[..range.start].bytes().filter(|&b| b == b'\n').count();
            let text = fresh[range.clone()].to_owned();
            preferred_excerpts.insert(
                hits.len(),
                Hit {
                    matched: Vec::new(),
                    snapshot: None,
                    path: b.path.clone(),
                    first,
                    last: first + text.lines().count() - 1,
                    bytes: range,
                    text,
                },
            );
        }
        seen.insert(b.path.clone());
        hits.push(Hit {
            matched: Vec::new(),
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
    Ok(SearchResult {
        declaration_parents: Default::default(),
        hits,
        preferred_excerpts,
        partial,
        declaration_matches: None,
        occurrences_omitted: false,
    })
}

#[cfg(test)]
mod tests {
    #[test]
    fn shared_source_selection_replaces_defaults_with_include() {
        use super::{compile_include, matches_source_filter};
        use std::path::Path;

        let scope = compile_include("*.txt").unwrap();
        for (path, default, scoped) in [
            ("sample.TsX", true, false),
            ("sample.txt", false, true),
            ("nested/sample.txt", false, false),
        ] {
            let path = Path::new(path);
            assert_eq!(matches_source_filter(path, None), default);
            assert_eq!(matches_source_filter(path, Some(&scope)), scoped);
        }
    }

    #[test]
    fn exact_call_completes_only_one_overlapping_expression() {
        let source = "let pad = 0;\n".repeat(4) + "const x = copy(\r\n  from,\r\n  to,\r\n);\r\n";
        let last = source.find("  to").unwrap();
        let range = super::complete_overlapping_call(
            &source,
            std::path::Path::new("app.ts"),
            0..last,
            "copy(from, to,)",
        )
        .unwrap();
        assert_eq!(
            &source[range],
            "const x = copy(\r\n  from,\r\n  to,\r\n);\r\n"
        );

        let repeated = source.clone() + "const y = copy(\r\n  from,\r\n  to,\r\n);\r\n";
        assert!(
            super::complete_overlapping_call(
                &repeated,
                std::path::Path::new("app.ts"),
                0..source.len() + 22,
                "copy(from, to,)",
            )
            .is_none()
        );

        // The enclosing complete literal result remains the existing window.
        assert!(
            super::complete_overlapping_call(
                "const result = copy(from, to);\n",
                std::path::Path::new("app.ts"),
                0..31,
                "copy(from, to)",
            )
            .is_none()
        );
    }

    #[test]
    fn exact_call_prefix_preserves_source_token_boundaries() {
        let path = std::path::Path::new("app.ts");
        let source =
            "let pad = 0;\n".repeat(10) + "const x = copy(typeof value,\n  another,\n  other);\n";
        let last = source.find("  another").unwrap();
        for query in ["copy(typeofvalue,", "copy(typeof val"] {
            assert!(super::complete_overlapping_call(&source, path, 0..last, query).is_none());
        }
        let range =
            super::complete_overlapping_call(&source, path, 0..last, "copy(typeof value,").unwrap();
        assert_eq!(
            &source[range],
            "const x = copy(typeof value,\n  another,\n  other);\n"
        );
    }

    #[test]
    fn typescript_overload_requires_one_valid_adjacent_body() {
        let path = std::path::Path::new("app.ts");
        let signature = "export function adapt(input: string): string\n";
        let body = "export function adapt(input: string) {\n  return input.trim()\n}\n";
        let source = format!("{signature}{body}const broken = ;\n");
        let range = super::typescript_overload_implementation(&source, path, 0, "adapt").unwrap();
        assert_eq!(&source[range], body);

        // These scopes have no single locally valid adjacent implementation.
        for source in [
            format!("{signature}export const fence = 42\n{body}"),
            format!("{signature}namespace Other {{\n{body}}}\n"),
            format!("{signature}{body}{body}"),
            format!("{signature}export function adapt(input: string) {{ return input + ; }}\n"),
            format!(
                "{signature}export function adapt(input: string) {{\n/* {} */\n return input\n}}\n",
                "long ".repeat(super::MAX_EXCERPT)
            ),
        ] {
            assert!(super::typescript_overload_implementation(&source, path, 0, "adapt").is_none());
        }

        let indented = format!(
            "{}{}export function adapt(input: string) {{\n{}}}\n",
            " ".repeat(128),
            signature,
            "  return input;\n".repeat(260),
        );
        assert!(super::typescript_overload_implementation(&indented, path, 128, "adapt").is_none());
    }

    use super::{PYTHON_PARSE_COUNT, search};
    use std::{cell::Cell, fs, io, path::PathBuf};

    struct FixtureDirectory(PathBuf);

    impl Drop for FixtureDirectory {
        fn drop(&mut self) {
            let _ = fs::remove_dir_all(&self.0);
        }
    }

    #[test]
    fn exact_code_expression_breaks_a_lexical_tie() -> io::Result<()> {
        let root = std::env::temp_dir().join(format!("astrograph-ranking-{}", std::process::id()));
        fs::create_dir(&root)?;
        let fixture = FixtureDirectory(root);
        let root = fixture.0.canonicalize()?;
        fs::write(root.join("a.ts"), "map get item 0")?;
        fs::write(root.join("z.ts"), "map.get(item[0])")?;

        for (query, expected) in [
            ("map.get", "z.ts"),
            ("get(item", "z.ts"),
            ("item[0]", "z.ts"),
            ("map get", "a.ts"),
            ("MAP.GET", "a.ts"),
        ] {
            let hits = search(&root, query, 1, None, &mut super::Warmup::default())?.hits;
            assert_eq!(hits.len(), 1, "{query}");
            assert_eq!(hits[0].path, std::path::Path::new(expected), "{query}");
        }
        Ok(())
    }

    #[test]
    fn implementation_lookup_keeps_test_evidence_available() -> io::Result<()> {
        let root =
            std::env::temp_dir().join(format!("astrograph-path-role-{}", std::process::id()));
        fs::create_dir(&root)?;
        let fixture = FixtureDirectory(root);
        let root = fixture.0.canonicalize()?;
        fs::create_dir(root.join("tests"))?;
        fs::write(root.join("tests/cache.ts"), "cache cache cache eviction")?;
        fs::write(root.join("store.ts"), "eviction cache")?;

        for (query, expected) in [
            ("cache eviction", "store.ts"),
            ("tests cache eviction", "tests/cache.ts"),
        ] {
            let hits = search(&root, query, 2, None, &mut super::Warmup::default())?.hits;
            assert_eq!(hits.len(), 2);
            assert_eq!(hits[0].path, std::path::Path::new(expected), "{query}");
        }
        Ok(())
    }

    #[test]
    fn exact_definition_returns_its_bounded_implementation() -> io::Result<()> {
        let root =
            std::env::temp_dir().join(format!("astrograph-definition-{}", std::process::id()));
        fs::create_dir(&root)?;
        let fixture = FixtureDirectory(root);
        let root = fixture.0.canonicalize()?;
        let source = format!(
            "# café\r\nasync def fold(\r\n    value,\r\n):\r\n{}    return value\r\n\r\ndef after(): pass\r\n",
            "    # implementation\r\n".repeat(18)
        );
        fs::write(root.join("store.py"), &source)?;
        fs::write(root.join("consumer.py"), "fold(fold(fold(input)))")?;

        let hits = search(&root, "fold", 1, None, &mut super::Warmup::default())?.hits;
        assert_eq!(hits[0].path, std::path::Path::new("store.py"));
        assert_eq!((hits[0].first, hits[0].last), (2, 23));
        assert_eq!(&source[hits[0].bytes.clone()], hits[0].text);
        assert!(hits[0].text.ends_with("return value\r\n"));
        Ok(())
    }

    #[test]
    fn same_indent_signatures_keep_the_body_and_stop_at_the_next_item() {
        for definition in [
            "function load()\n{\n    return 42;\n}\n",
            "fn load<T>(x: T) -> T\nwhere\n    T: Copy,\n{\n    x\n}\n",
            "fn load<T>(x: T) -> T\nwhere T: Copy\n{\n    x\n}\n",
        ] {
            let source = format!("{definition}fn another() {{}}\n");
            assert_eq!(super::definition_window(&source), definition.len());
        }
    }

    #[test]
    fn dedented_python_comments_do_not_end_the_implementation() {
        let source = "def handler():\n    error = 1\n# still inside the function\n    return error\n\ndef adjacent():\n    return 2\n";
        let term = "error".to_owned();
        let selected = super::enclosing_python_function(
            source,
            source.find("    error").unwrap(),
            3,
            100,
            &[&term],
        );
        // The complete four-line function exceeds the original three lines.
        assert!(
            selected.is_none(),
            "a comment cannot certify a complete body"
        );
    }

    #[test]
    fn dedented_python_continuation_does_not_end_the_implementation() {
        let source = "def handler():\n    error = (\n'exception)'\n    )\n    return error\n";
        let term = "error".to_owned();
        assert!(
            super::enclosing_python_function(
                source,
                source.find("    error").unwrap(),
                4,
                200,
                &[&term],
            )
            .is_none()
        );
    }

    #[test]
    fn incomplete_python_boundaries_keep_the_original_passage() {
        let term = "error".to_owned();
        let terms = [&term];
        let definition = "def handler():\n    error = 1\n    return error\n";
        let start = definition.find("    error").unwrap();
        let quoted = format!("\"\"\"\n{definition}\"\"\"\n");
        assert!(
            super::enclosing_python_function(
                &quoted,
                quoted.find("    error").unwrap(),
                6,
                200,
                &terms,
            )
            .is_none()
        );
        assert!(super::enclosing_python_function(definition, start, 2, 200, &terms).is_none());
        assert!(super::enclosing_python_function(definition, start, 6, 14, &terms).is_none());
        let long = format!(
            "def handler():\n{}    return error\n",
            "    error = 1\n".repeat(300)
        );
        assert!(
            super::enclosing_python_function(&long, start, 8, super::MAX_EXCERPT, &terms,)
                .is_none()
        );
    }

    #[test]
    fn python_replacement_keeps_all_original_query_terms() {
        let terms = ["error".to_owned(), "exception".to_owned()];
        let query_terms: Vec<_> = terms.iter().collect();
        let original = "    return 'error'\n\ndef dispatch():\n    return 'error exception'\n";
        let replacement = "def setup():\n    return 'error'\n";
        assert!(!super::preserves_matched_terms(
            original,
            replacement,
            &query_terms
        ));
        assert!(super::preserves_matched_terms(
            original,
            "def dispatch():\n    return 'error exception'\n",
            &query_terms,
        ));
    }

    #[test]
    fn bounded_python_condition_includes_its_direct_action() {
        let source = concat!(
            "def run_dispatch(queue):\n",
            "    for attempt in range(DEFAULT_ATTEMPTS):\n",
            "        result = queue.next()\n",
            "        if result is None:\n",
            "            continue\n",
            "        if result.cancelled:\n",
            "            return discard(\n",
            "                result,\n",
            "                reason=\"cancelled delivery\",\n",
            "            )\n",
            "        return result\n",
            "    return None\n",
            "\n",
            "def discard(result, reason):\n",
            "    result.stop(reason)\n",
            "    return False\n",
        );
        let original_start = source.find("            return discard").unwrap();
        let original_end = source.len();
        let terms = [
            "cancelled".to_owned(),
            "delivery".to_owned(),
            "discard".to_owned(),
            "result".to_owned(),
        ];
        let query_terms: Vec<_> = terms.iter().collect();
        let selected = super::evidence_window(
            source,
            std::path::Path::new("dispatch.py"),
            original_start..original_end,
            &query_terms,
            "cancelled delivery discard result",
        );
        let literal = "reason".to_owned();
        assert_eq!(
            super::evidence_window(
                source,
                std::path::Path::new("dispatch.py"),
                original_start..original_end,
                &[&literal],
                "reason=",
            ),
            None,
        );
        assert_eq!(
            selected.map(|range| &source[range]),
            Some(
                "        if result.cancelled:\n            return discard(\n                result,\n                reason=\"cancelled delivery\",\n            )\n",
            )
        );
    }

    #[test]
    fn python_excerpt_decisions_parse_one_verified_snapshot() -> io::Result<()> {
        PYTHON_PARSE_COUNT.with(|count| count.set(0));
        let root = std::env::temp_dir().join(format!(
            "astrograph-python-parse-count-{}",
            std::process::id()
        ));
        fs::create_dir(&root)?;
        let fixture = FixtureDirectory(root);
        let root = fixture.0.canonicalize()?;
        fs::write(
            root.join("dispatch.py"),
            concat!(
                "def run_dispatch(queue):\n",
                "    result = queue.next()\n",
                "    if result.cancelled:\n",
                "        return discard(result, reason='cancelled delivery')\n",
                "    return result\n",
                "\n",
                "def discard(result, reason):\n",
                "    result.stop(reason)\n",
                "    return False\n",
            ),
        )?;
        let _ = search(
            &root,
            "cancelled delivery discard result",
            1,
            None,
            &mut super::Warmup::default(),
        )?;
        assert_eq!(PYTHON_PARSE_COUNT.with(Cell::get), 1);
        Ok(())
    }

    #[test]
    fn python_parser_selects_a_real_handler_after_a_docstring() {
        let source = concat!(
            "\"\"\"Supported source. 🍐\"\"\"\r\n",
            "\r\n",
            "def handler():\r\n",
            "    return f'error {1 + 1}'\r\n",
        );
        let term = "error".to_owned();
        let start = source.find("    return").unwrap();
        let (back, range) =
            super::enclosing_python_function(source, start, 3, 200, &[&term]).unwrap();
        assert_eq!(back, 1);
        assert_eq!(
            &source[range],
            "def handler():\r\n    return f'error {1 + 1}'\r\n"
        );
    }

    #[test]
    fn quote_count_cannot_make_template_text_a_function() {
        let source = concat!(
            "QUOTE = '\"\"\"'\n",
            "TEMPLATE = \"\"\"\n",
            "def handler():\n",
            "    return 'error'\n",
            "other\n",
            "\"\"\"\n",
        );
        let term = "error".to_owned();
        assert!(
            super::enclosing_python_function(
                source,
                source.find("    return").unwrap(),
                6,
                200,
                &[&term],
            )
            .is_none()
        );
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
