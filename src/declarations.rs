//! Shared declaration traversal with exact-lookup and outline projections.
use crate::search::{Hit, MAX_EXCERPT, PendingSource, SearchResult, read_source};
use crate::walker;
use globset::GlobMatcher;
use std::{io, path::Path};

#[derive(serde::Serialize, serde::Deserialize)]
pub(crate) struct Declaration {
    name: std::ops::Range<usize>,
    span: std::ops::Range<usize>,
    first_line: usize,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    parent: Option<std::ops::Range<usize>>,
}

// None records incomplete syntax coverage, including on a warm lookup.
pub(crate) type Declarations = Option<Vec<Declaration>>;

mod catalogue;
mod dialect;
mod engine;
pub(crate) mod overloads;
mod projection;
mod provider;
mod registered;

pub(crate) use dialect::Dialect;

pub(crate) fn include_cache_inputs(hash: &mut blake3::Hasher) {
    hash.update(include_bytes!("declarations/dialect.rs"));
    hash.update(include_bytes!("declarations/catalogue.rs"));
    hash.update(include_bytes!("declarations/engine.rs"));
    hash.update(include_bytes!("declarations/projection.rs"));
    hash.update(include_bytes!("declarations/provider.rs"));
    hash.update(include_bytes!("declarations/registered.rs"));
    hash.update(include_bytes!("declarations/registered/validity.rs"));
}

pub(crate) fn include_dialect_cache_inputs(hash: &mut blake3::Hasher, syntax: Dialect) {
    catalogue::include_cache_inputs(hash, syntax);
}

pub(crate) fn parse_python_syntax(source: &str) -> Option<tree_sitter::Tree> {
    registered::parse_python_syntax(source)
}

pub(crate) fn module_specifier(token: &str) -> Option<std::borrow::Cow<'_, str>> {
    registered::module_specifier(token)
}

// A recovered tree locates a candidate. Validate the entire candidate slice
// with parse_javascript before it influences a source excerpt.
pub(crate) fn parse_typescript_syntax(source: &str, syntax: Dialect) -> Option<tree_sitter::Tree> {
    registered::parse_typescript_syntax(source, syntax)
}

pub(crate) fn parse_javascript(source: &str, syntax: Dialect) -> Option<tree_sitter::Tree> {
    registered::parse_javascript(source, syntax)
}

pub(crate) fn javascript_comment_spans(
    source: &str,
    syntax: Dialect,
) -> Option<Vec<std::ops::Range<usize>>> {
    registered::comment_spans(source, syntax)
}

pub(crate) fn source_type(path: &Path) -> Option<Dialect> {
    Dialect::from_path(path).filter(|syntax| syntax.is_typescript())
}

/// Registered grammars for declaration discovery and index preparation.
/// TypeScript-only consumers continue using `source_type`.
pub(crate) fn declaration_source_type(path: &Path) -> Option<Dialect> {
    Dialect::from_declaration_path(path)
}

#[derive(Debug)]
pub(crate) enum OutlineError {
    Unavailable(provider::Unavailable),
    InvalidSource,
}

impl OutlineError {
    pub(crate) fn reason(&self) -> &'static str {
        match self {
            Self::Unavailable(_) => "declaration registration unavailable",
            Self::InvalidSource => "unparsable outline source",
        }
    }
}

impl std::fmt::Display for OutlineError {
    fn fmt(&self, out: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            Self::Unavailable(error) => {
                write!(out, "declaration registration unavailable: {error}")
            }
            Self::InvalidSource => out.write_str(self.reason()),
        }
    }
}

fn extract_source(source: &str, syntax: Dialect, collect_spans: bool) -> Declarations {
    extract_observed(source, syntax, collect_spans, |_| {})
}
fn extract_observed(
    source: &str,
    syntax: Dialect,
    collect_spans: bool,
    observe: impl FnOnce(&tree_sitter::Tree),
) -> Declarations {
    let records = registered::extract_observed(source, syntax, collect_spans, observe)?;
    if records.is_empty() {
        return Some(Vec::new());
    }
    let lines = std::iter::once(0)
        .chain(source.match_indices('\n').map(|(index, _)| index + 1))
        .collect::<Vec<_>>();
    let mut declarations = records
        .iter()
        .filter_map(|record| record.declaration(&lines))
        .collect::<Vec<_>>();
    declarations.sort_by_key(|record| record.span.start);
    Some(declarations)
}

pub(crate) fn outline(
    source: &str,
    syntax: Dialect,
) -> Result<Vec<projection::Outline<'_>>, OutlineError> {
    provider::ready(syntax).map_err(OutlineError::Unavailable)?;
    let records = registered::extract(source, syntax, true).ok_or(OutlineError::InvalidSource)?;
    Ok(records
        .into_iter()
        .filter_map(|record| record.into_outline())
        .collect())
}

pub(crate) fn changed_source_type(path: &Path) -> Option<Dialect> {
    catalogue::select_for(path, catalogue::Operation::ChangedSymbols)
}

pub(crate) fn prepared_csharp_source_type(path: &Path) -> Option<Dialect> {
    catalogue::select_for(path, catalogue::Operation::PreparedCsharp)
}

/// Live evidence from one literal file, within the existing extractor's scope.
#[derive(serde::Serialize)]
pub(crate) struct Lookup {
    status: &'static str,
    source_coverage: &'static str,
    #[serde(skip_serializing_if = "Option::is_none")]
    reason: Option<&'static str>,
    #[serde(skip_serializing_if = "Option::is_none")]
    match_count: Option<usize>,
    hits: Vec<Evidence>,
    #[serde(skip_serializing_if = "std::ops::Not::not")]
    hits_omitted: bool,
}

#[derive(serde::Serialize)]
struct Evidence {
    path: std::path::PathBuf,
    start_line: usize,
    end_line: usize,
    start_byte: usize,
    end_byte: usize,
    excerpt: String,
    #[serde(skip_serializing_if = "Option::is_none")]
    parent: Option<String>,
}

pub(crate) fn lookup(root: &Path, path: &Path, name: &str) -> Lookup {
    let unresolved = |reason| Lookup {
        status: "unresolved",
        source_coverage: "partial",
        reason: Some(reason),
        match_count: None,
        hits: Vec::new(),
        hits_omitted: false,
    };
    let Some(syntax) = declaration_source_type(path) else {
        return unresolved("unsupported declaration source");
    };
    if !walker::eligible_path(root, path) {
        return unresolved("source unavailable");
    }
    let Some(source) = read_source(root, path) else {
        return unresolved("source unavailable");
    };
    if provider::ready(syntax).is_err() {
        return unresolved("declaration registration unavailable");
    }
    // Always parse, even for an absent name: invalid syntax cannot prove a miss.
    let mut signatures = std::collections::HashSet::new();
    let Some(records) = extract_observed(&source, syntax, true, |tree| {
        if syntax.is_typescript() && !syntax.is_typescript_definition() {
            signatures = overloads::signatures(tree.root_node(), &source);
        }
    }) else {
        return unresolved("unparsable declaration source");
    };
    let mut result = Lookup {
        status: "missing",
        source_coverage: "complete",
        reason: None,
        match_count: Some(0),
        hits: Vec::new(),
        hits_omitted: false,
    };
    let mut count = 0;
    for record in records {
        if signatures.contains(&record.name.start) || source.get(record.name) != Some(name) {
            continue;
        }
        count += 1;
        if record.span.len() > MAX_EXCERPT {
            result.source_coverage = "partial";
            result.hits_omitted = true;
            continue;
        }
        if result.hits.len() == 10 {
            result.hits_omitted = true;
            continue;
        }
        let text = &source[record.span.clone()];
        result.hits.push(Evidence {
            parent: record.parent.map(|range| source[range].to_owned()),
            path: path.to_owned(),
            start_line: record.first_line,
            end_line: record.first_line + text.lines().count() - 1,
            start_byte: record.span.start,
            end_byte: record.span.end,
            excerpt: text.to_owned(),
        });
    }
    // Recheck identity, content and eligibility before publishing even a miss.
    if !walker::eligible_path(root, path) || read_source(root, path).as_deref() != Some(&source) {
        return unresolved("source changed during lookup");
    }
    result.match_count = Some(count);
    result.status = match count {
        0 => "missing",
        1 => "resolved",
        _ => "ambiguous",
    };
    result
}

pub(crate) fn populate(index: &crate::index::Index, source: &str, syntax: Dialect) {
    if provider::ready(syntax).is_err() {
        return;
    }
    index.write(
        &index.declaration_key(syntax, source),
        &extract_source(source, syntax, true),
    );
}

pub(crate) enum PrepareRecord {
    Reused,
    Written,
    Unprepared,
}

pub(crate) fn prepare_record(
    index: &crate::index::Index,
    source: &str,
    syntax: Dialect,
    observe: impl FnOnce(&tree_sitter::Tree),
) -> PrepareRecord {
    if provider::ready(syntax).is_err() {
        return PrepareRecord::Unprepared;
    }
    let key = index.declaration_key(syntax, source);
    match index.read::<Declarations>(&key) {
        Some(Some(_)) => PrepareRecord::Reused,
        Some(None) => PrepareRecord::Unprepared,
        None => match extract_observed(source, syntax, true, observe) {
            Some(records) if index.write_checked(&key, &records) => PrepareRecord::Written,
            _ => PrepareRecord::Unprepared,
        },
    }
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum SearchMode {
    Exact,
    Selections,
    Ranked,
}

pub(crate) fn search(
    root: &Path,
    name: &str,
    limit: usize,
    include: Option<&GlobMatcher>,
    mode: SearchMode,
    warmup: &mut crate::search::Warmup,
) -> io::Result<SearchResult> {
    use heck::ToSnakeCase;

    let generation = warmup.capture_generation(root);

    let select = mode == SearchMode::Selections;
    let query_words = (mode == SearchMode::Ranked).then(|| name.to_snake_case());
    let enabled = crate::index::enabled();
    let index = generation.and_then(|scope| crate::index::Index::declarations(root, false, scope));
    let mut parsed = 0usize;
    let mut reused = 0usize;
    let mut paths = walker::discover(root)?;
    paths.sort_unstable();
    let mut match_count = 0;
    let mut ranked_hits = Vec::new();
    let mut result = SearchResult {
        declaration_parents: Default::default(),
        hits: Vec::new(),
        preferred_excerpts: Default::default(),
        partial: false,
        declaration_matches: None,
        occurrences_omitted: false,
    };
    for path in paths {
        if path.to_str().is_none() {
            result.partial = true;
            continue;
        }
        if include.is_some_and(|pattern| !pattern.is_match(&path)) {
            continue;
        }
        let Some(syntax) = declaration_source_type(&path) else {
            continue;
        };
        let Some(source) = read_source(root, &path) else {
            result.partial = true;
            continue;
        };
        if provider::ready(syntax).is_err() {
            result.partial = true;
            continue;
        }
        let entry = index
            .as_ref()
            .map(|db| (db, db.declaration_key(syntax, &source)));
        let cached = entry.as_ref().and_then(|(db, key)| db.read(key));
        let populate = enabled && cached.is_none();
        let records = if let Some(records) = cached {
            reused += 1;
            records
        } else {
            parsed += 1;
            let retain_spans = query_words.is_some() || source.contains(name);
            let records = extract_source(&source, syntax, retain_spans);
            if !retain_spans && records.is_some() {
                if populate {
                    warmup.retain(source.len(), || PendingSource::Declaration {
                        source,
                        syntax,
                    });
                }
                continue;
            }
            records
        };
        let Some(matches) = &records else {
            result.partial = true;
            if populate {
                warmup.retain(source.len(), || PendingSource::Extracted {
                    source,
                    syntax,
                    records: None,
                });
            }
            continue;
        };
        let previous = result.hits.len();
        let mut found = 0;
        let mut file_ranked_hits = Vec::new();
        for record in matches {
            let Some(symbol_name) = source.get(record.name.clone()) else {
                continue;
            };
            let rank = if let Some(words) = &query_words {
                let Some(rank) = ranked_name(name, words, symbol_name) else {
                    continue;
                };
                Some(rank)
            } else if symbol_name == name {
                None
            } else {
                continue;
            };
            found += 1;
            let bytes = record.span.clone();
            if bytes.len() > MAX_EXCERPT {
                result.partial = true;
                continue;
            }
            if rank.is_none() && result.hits.len() >= limit {
                continue;
            }
            let Some(text) = source.get(bytes.clone()) else {
                result.partial = true;
                continue;
            };
            let first = record.first_line;
            let parent = record.parent.as_ref().map(|range| &source[range.clone()]);
            if let Some(rank) = rank {
                if let Some(slot) = ranked_slot(&file_ranked_hits, limit, rank, &path, bytes.start)
                {
                    let hit = declaration_hit(&path, first, bytes, text);
                    insert_ranked(
                        &mut file_ranked_hits,
                        limit,
                        slot,
                        RankedHit {
                            rank,
                            hit,
                            parent: parent.map(str::to_owned),
                        },
                    );
                }
            } else {
                if let Some(parent) = parent {
                    result
                        .declaration_parents
                        .entry(path.clone())
                        .or_default()
                        .insert(bytes.start, parent.to_owned());
                }
                result.hits.push(declaration_hit(&path, first, bytes, text));
            }
        }
        if result.hits.len() > previous || (!select && found > 0) {
            if read_source(root, &path).as_deref() != Some(&source) {
                result.hits.truncate(previous);
                result.partial = true;
            } else {
                match_count += found;
                if select && result.hits.len() > previous {
                    let snapshot: std::sync::Arc<str> = source.as_str().into();
                    for hit in &mut result.hits[previous..] {
                        hit.snapshot = Some(snapshot.clone());
                    }
                }
                for entry in file_ranked_hits {
                    // Validate the file before allowing it to displace an accepted hit.
                    let RankedHit { rank, hit, parent } = entry;
                    let slot = ranked_slot(&ranked_hits, limit, rank, &hit.path, hit.bytes.start);
                    if let Some(slot) = slot {
                        insert_ranked(
                            &mut ranked_hits,
                            limit,
                            slot,
                            RankedHit { rank, hit, parent },
                        );
                    }
                }
            }
        }
        if populate {
            let size = source.len() + matches.capacity() * std::mem::size_of::<Declaration>();
            warmup.retain(size, || PendingSource::Extracted {
                source,
                syntax,
                records,
            });
        }
    }
    for RankedHit { hit, parent, .. } in ranked_hits {
        if let Some(parent) = parent {
            result
                .declaration_parents
                .entry(hit.path.clone())
                .or_default()
                .insert(hit.bytes.start, parent);
        }
        result.hits.push(hit);
    }
    if std::env::var_os("ASTROGRAPH_INDEX_STATS").as_deref() == Some(std::ffi::OsStr::new("1")) {
        eprintln!("astrograph declarations parsed={parsed} reused={reused}");
    }
    // Selection handles retain their frozen payload; other modes publish counts.
    result.declaration_matches = (!select).then_some(match_count);
    Ok(result)
}

fn declaration_hit(path: &Path, first: usize, bytes: std::ops::Range<usize>, text: &str) -> Hit {
    Hit {
        matched: Vec::new(),
        snapshot: None,
        path: path.to_owned(),
        first,
        last: first + text.lines().count() - 1,
        bytes,
        text: text.to_owned(),
    }
}

#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
enum NameRank {
    Prefix,
    WholeWords,
    Exact,
}

struct RankedHit {
    rank: NameRank,
    hit: Hit,
    parent: Option<String>,
}

fn ranked_slot(
    hits: &[RankedHit],
    limit: usize,
    rank: NameRank,
    path: &Path,
    offset: usize,
) -> Option<usize> {
    use std::cmp::Reverse;

    let key = (Reverse(rank), path, offset);
    let slot = hits.partition_point(|current| {
        (
            Reverse(current.rank),
            current.hit.path.as_path(),
            current.hit.bytes.start,
        ) <= key
    });
    (slot < limit).then_some(slot)
}

fn insert_ranked(hits: &mut Vec<RankedHit>, limit: usize, slot: usize, entry: RankedHit) {
    if hits.len() == limit {
        hits.pop();
    }
    hits.insert(slot, entry);
}

fn ranked_name(query: &str, query_words: &str, candidate: &str) -> Option<NameRank> {
    use heck::ToSnakeCase;

    if query == candidate {
        return Some(NameRank::Exact);
    }
    if query_words.is_empty() {
        return None;
    }
    let candidate = candidate.to_snake_case();
    let matches = |allow_prefix| {
        let mut words = candidate.split('_');
        query_words.split('_').all(|query| {
            words.any(|word| word == query || (allow_prefix && word.starts_with(query)))
        })
    };
    if matches(false) {
        Some(NameRank::WholeWords)
    } else if matches(true) {
        Some(NameRank::Prefix)
    } else {
        None
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ranked_names_prefer_complete_words_and_split_acronyms() {
        assert!(matches!(
            ranked_name(
                "invoice exporter",
                "invoice_exporter",
                "InvoicesInvoiceExporter"
            ),
            Some(NameRank::WholeWords)
        ));
        assert!(matches!(
            ranked_name("invoice exporter", "invoice_exporter", "InvoicesExporter"),
            Some(NameRank::Prefix)
        ));
        assert!(matches!(
            ranked_name("HTTP Server", "http_server", "getHTTPServer"),
            Some(NameRank::WholeWords)
        ));
    }
    use proptest::prelude::*;
    use proptest::test_runner::{Config, TestRunner};
    use std::fs;

    #[test]
    fn shared_projection_keeps_module_scope_and_lookup_bounds() {
        let source = "declare function ambient(): void;\nexport class C { @mark method() {} \"quoted\"() {} [key]() {} }\nfunction top() { function nested() {} }";
        let records = extract_source(source, Dialect::ts(), true).expect("valid fixture");
        let rows = outline(source, Dialect::ts())
            .unwrap()
            .into_iter()
            .map(|row| {
                (
                    row.name.into_owned(),
                    row.kind,
                    row.parent.map(|parent| parent.into_owned()),
                    source[row.span].to_owned(),
                )
            })
            .collect::<Vec<_>>();
        assert_eq!(
            rows,
            vec![
                (
                    "ambient".into(),
                    "function",
                    None,
                    "declare function ambient(): void;".into()
                ),
                (
                    "C".into(),
                    "class",
                    None,
                    "class C { @mark method() {} \"quoted\"() {} [key]() {} }".into()
                ),
                (
                    "method".into(),
                    "method",
                    Some("C".into()),
                    "@mark method() {}".into()
                ),
                (
                    "quoted".into(),
                    "method",
                    Some("C".into()),
                    "\"quoted\"() {}".into()
                ),
                (
                    "top".into(),
                    "function",
                    None,
                    "function top() { function nested() {} }".into()
                ),
            ]
        );
        let names: Vec<_> = records.iter().map(|r| &source[r.name.clone()]).collect();
        assert_eq!(names, ["ambient", "C", "method", "top", "nested"]);
        let method = records
            .iter()
            .find(|r| &source[r.name.clone()] == "method")
            .unwrap();
        assert_eq!(&source[method.span.clone()], "method() {}");
    }

    #[test]
    fn decorator_declarations_precede_the_decorated_method() {
        let source = "class C { @dec({ target() {} }) target() {} }";
        let records = extract_source(source, Dialect::ts(), true).expect("valid decorated class");
        let starts: Vec<_> = records
            .iter()
            .filter(|r| &source[r.name.clone()] == "target")
            .map(|r| r.span.start)
            .collect();
        assert_eq!(
            starts,
            source
                .match_indices("target()")
                .map(|(i, _)| i)
                .collect::<Vec<_>>()
        );
    }

    #[test]
    fn signatures_decorators_and_loop_bindings_keep_their_source_bounds() {
        let source = concat!(
            "// café\r\n",
            "declare /* trivia */ function task(n: number): void;\r\n",
            "interface Api { handle(): void; }\r\n",
            "class C { @mark #refresh() {} }\r\n",
            "for (const value of items) { const result = () => value; }",
        );
        let records = extract_source(source, Dialect::ts(), true).expect("fixture should parse");
        let actual: Vec<_> = records
            .iter()
            .map(|d| {
                (
                    &source[d.name.clone()],
                    &source[d.span.clone()],
                    d.first_line,
                )
            })
            .collect();
        assert_eq!(
            actual,
            [
                ("task", "function task(n: number): void;", 2),
                ("Api", "interface Api { handle(): void; }", 3),
                ("handle", "handle(): void", 3),
                ("C", "class C { @mark #refresh() {} }", 4),
                ("#refresh", "#refresh() {}", 4),
                ("result", "result = () => value", 5),
            ]
        );
    }

    #[test]
    fn generated_bindings_recover_the_exact_live_bytes() -> Result<(), Box<dyn std::error::Error>> {
        let directory =
            std::env::temp_dir().join(format!("astrograph-bindings-{}", std::process::id()));
        fs::create_dir(&directory)?;
        let root = directory.canonicalize()?;
        let cases = (1usize..15, "[a-z]{1,10}", prop::bool::ANY, prop::bool::ANY);
        let result = TestRunner::new(Config {
            cases: 32,
            ..Config::default()
        })
        .run(&cases, |(padding, suffix, crlf, jsx)| {
            let newline = if crlf { "\r\n" } else { "\n" };
            let prefix = format!("// café 梨 🍐{newline}").repeat(padding);
            let name = format!("choose_{suffix}");
            let value = if jsx { "<button/>" } else { "42" };
            let binding = format!("{name} = () => {{{newline}  return {value};{newline}}}");
            let source = format!("{prefix}export const {binding};{newline}");
            let path = root.join(if jsx { "picker.tsx" } else { "picker.ts" });
            fs::write(&path, &source)?;
            let found = search(
                &root,
                &name,
                2,
                None,
                SearchMode::Exact,
                &mut crate::search::Warmup::default(),
            )?;
            fs::remove_file(path)?;
            prop_assert!(!found.partial);
            prop_assert_eq!(found.hits.len(), 1);
            let hit = &found.hits[0];
            let start = prefix.len() + "export const ".len();
            prop_assert_eq!(hit.bytes.clone(), start..start + binding.len());
            prop_assert_eq!(&hit.text, &binding);
            prop_assert_eq!((hit.first, hit.last), (padding + 1, padding + 3));
            Ok(())
        });
        fs::remove_dir_all(directory)?;
        result?;
        Ok(())
    }
}
