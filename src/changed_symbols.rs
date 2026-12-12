//! Compare registered named functions in committed and live source.

use crate::{committed_source, declarations, local_import, response, search};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    ops::Range,
    path::{Path, PathBuf},
};

#[derive(Eq, Ord, PartialEq, PartialOrd)]
struct Symbol {
    name: String,
    owner: Option<String>,
    kind: &'static str,
}

struct Snapshot<'a> {
    source: &'a str,
    identity: String,
    lines: Vec<usize>,
    symbols: BTreeMap<Symbol, Vec<Range<usize>>>,
}

impl<'a> Snapshot<'a> {
    fn new(root: &Path, path: &Path, source: &'a str) -> Result<Self, String> {
        let dialect = declarations::source_type(path);
        let python = path
            .extension()
            .is_some_and(|ext| ext.eq_ignore_ascii_case("py"));
        if dialect.is_none() && !python {
            return Err("unsupported changed-symbol source".into());
        }
        let mut symbols: BTreeMap<_, Vec<_>> = BTreeMap::new();
        declarations::outline(source, dialect, &mut |name, kind, owner, span| {
            if kind == "function" || (python && kind == "method") {
                symbols
                    .entry(Symbol {
                        name: name.into(),
                        owner: owner.map(str::to_owned),
                        kind,
                    })
                    .or_default()
                    .push(span);
            }
        })
        .ok_or("source is invalid or outside the supported declaration subset")?;
        Ok(Self {
            source,
            identity: local_import::source_identity(root, path, source),
            lines: std::iter::once(0)
                .chain(source.match_indices('\n').map(|(index, _)| index + 1))
                .collect(),
            symbols,
        })
    }

    fn evidence(&self, path: &Path, span: &Range<usize>, version: &str) -> Value {
        let mut row = json!({
            "path":path, "version":version, "source_identity":self.identity,
            "start_byte":span.start, "end_byte":span.end,
            "start_line":self.lines.partition_point(|&offset| offset <= span.start),
            "end_line":self.lines.partition_point(|&offset| offset < span.end),
        });
        if span.len() <= search::MAX_EXCERPT {
            row["excerpt"] = json!(&self.source[span.clone()]);
        } else {
            row["excerpt_omitted"] = json!(true);
        }
        row
    }
}

struct Change<'a> {
    symbol: &'a Symbol,
    kind: &'static str,
    before: Option<&'a Range<usize>>,
    after: Option<&'a Range<usize>>,
}

fn compare<'a>(before: &'a Snapshot<'_>, after: &'a Snapshot<'_>) -> (Vec<Change<'a>>, bool) {
    let keys: BTreeSet<_> = before.symbols.keys().chain(after.symbols.keys()).collect();
    let mut ambiguous = false;
    let mut changes = Vec::new();
    for symbol in keys {
        let old = before
            .symbols
            .get(symbol)
            .map(Vec::as_slice)
            .unwrap_or_default();
        let new = after
            .symbols
            .get(symbol)
            .map(Vec::as_slice)
            .unwrap_or_default();
        let equal = old
            .iter()
            .map(|range| &before.source[range.clone()])
            .eq(new.iter().map(|range| &after.source[range.clone()]));
        if equal {
            continue;
        }
        let kind = match (old, new) {
            ([_], []) => "removed",
            ([], [_]) => "added",
            ([_], [_]) => "modified",
            _ => {
                ambiguous = true;
                continue;
            }
        };
        changes.push(Change {
            symbol,
            kind,
            before: old.first(),
            after: new.first(),
        });
    }
    (changes, ambiguous)
}

fn change_row(
    path: &Path,
    before: &Snapshot<'_>,
    after: &Snapshot<'_>,
    change: Change<'_>,
) -> Value {
    json!({
        "kind":change.kind, "name":change.symbol.name, "owner":change.symbol.owner,
        "symbol_kind":change.symbol.kind,
        "before":change.before.map(|span| before.evidence(path, span, "before")),
        "after":change.after.map(|span| after.evidence(path, span, "after")),
    })
}

pub(crate) fn compare_sources(
    root: &Path,
    path: &Path,
    before: &str,
    after: &str,
) -> Result<(Vec<Value>, bool), String> {
    let before = Snapshot::new(root, path, before)?;
    let after = Snapshot::new(root, path, after)?;
    let (changes, ambiguous) = compare(&before, &after);
    Ok((
        changes
            .into_iter()
            .map(|change| change_row(path, &before, &after, change))
            .collect(),
        ambiguous,
    ))
}

fn render(value: &Value, mcp: bool) -> Value {
    if mcp {
        json!({"content":[{"type":"text","text":value.to_string()}]})
    } else {
        value.clone()
    }
}

pub(crate) fn bounded(
    mut value: Value,
    rows: impl Iterator<Item = Value>,
    budget: usize,
    mcp: bool,
) -> Value {
    let mut used = render(&value, mcp).to_string().len();
    let mut prefix = Vec::new();
    let mut truncated = false;
    for row in rows {
        let count = prefix.len() + 1;
        used += response::outline_row_bytes(&row, mcp)
            + usize::from(count > 1)
            + count.to_string().len()
            - prefix.len().max(1).to_string().len();
        if used > budget {
            truncated = true;
            break;
        }
        prefix.push(row);
    }
    if truncated {
        value["source_coverage"] = json!("partial");
        value["budget_truncated"] = json!(true);
    }
    loop {
        value["change_count"] = json!(prefix.len());
        value["changes"] = json!(prefix);
        let result = render(&value, mcp);
        if result.to_string().len() <= budget {
            return result;
        }
        if prefix.pop().is_none() {
            return render(
                &json!({"status":"resolved", "source_coverage":"partial", "changes":[],
                "change_count":0, "budget_truncated":true}),
                mcp,
            );
        }
    }
}

pub(crate) fn lookup(root: &Path, args: &Value, mcp: bool) -> Result<Value, String> {
    let object = args.as_object().ok_or("expected arguments object")?;
    if object
        .keys()
        .any(|key| !["repo", "path", "max_result_bytes"].contains(&key.as_str()))
    {
        return Err("unknown changed-symbols argument".into());
    }
    let repo = args
        .get("repo")
        .and_then(Value::as_str)
        .ok_or("expected repo")?;
    if Path::new(repo).canonicalize().ok().as_deref() != Some(root) {
        return Err("repo must identify the active checkout".into());
    }
    let path = PathBuf::from(
        args.get("path")
            .and_then(Value::as_str)
            .filter(|value| crate::mcp::valid_source_argument(value))
            .ok_or("expected path")?,
    );
    let budget = match args.get("max_result_bytes") {
        None => 16_384,
        Some(value) => value
            .as_u64()
            .and_then(|n| u32::try_from(n).ok())
            .filter(|&n| n >= response::MIN_RESULT_BYTES)
            .ok_or("invalid max_result_bytes")?,
    }
    .min(1024 * 1024) as usize;
    let (revision, committed) = committed_source::read(root, &path)?;
    let live = search::read_source(root, &path)
        .ok_or("current source is missing, invalid or unsupported")?;
    let before = Snapshot::new(root, &path, &committed)?;
    let after = Snapshot::new(root, &path, &live)?;
    let (changes, ambiguous) = compare(&before, &after);
    let mut value = json!({
        "status":"resolved", "path":path, "before_revision":revision,
        "before_source_identity":before.identity, "after_source_identity":after.identity,
        "changes":[], "change_count":0,
        "source_coverage":if ambiguous { "partial" } else { "supported_subset" },
    });
    if ambiguous {
        value["ambiguous_pairing"] = json!(true);
    }
    let rows = changes
        .into_iter()
        .map(|change| change_row(&path, &before, &after, change));
    let result = bounded(value, rows, budget, mcp);
    if search::read_source(root, &path).as_deref() != Some(&live) {
        return Err("current source changed during changed-symbol comparison; retry".into());
    }
    Ok(result)
}
