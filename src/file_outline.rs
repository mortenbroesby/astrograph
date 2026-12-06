//! Fresh file and bounded directory navigation. Parser spans and display lines share one snapshot.
use crate::{response, search, walker};
use oxc_span::SourceType;
use serde_json::Value;
use std::path::{Component, Path};

pub(crate) const DEFAULT_LIMIT: usize = 100;
pub(crate) const MAX_LIMIT: usize = 1000;
pub(crate) const DEFAULT_BYTES: u32 = 16 * 1024;
const MAX_BYTES: u32 = 64 * 1024;

pub(crate) fn byte_budget(requested: Option<u32>) -> usize {
    requested.unwrap_or(DEFAULT_BYTES).min(MAX_BYTES) as usize
}

#[derive(serde::Serialize)]
pub(crate) struct Outline {
    pub status: &'static str,
    pub source_coverage: &'static str,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub reason: Option<&'static str>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub entry_count: Option<usize>,
    pub entries: Vec<Value>,
    pub entries_omitted: bool,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub budget_truncated: Option<bool>,
}

#[derive(serde::Serialize)]
struct Entry<'a> {
    path: &'a Path,
    name: &'a str,
    kind: &'static str,
    parent: Option<&'a str>,
    start_line: usize,
    end_line: usize,
    start_byte: usize,
    end_byte: usize,
}

struct Rows<'s> {
    path: &'s Path,
    line_starts: Vec<usize>,
    entries: Vec<Value>,
    limit: usize,
    count: usize,
    bytes_left: usize,
    budget_truncated: bool,
    mcp: bool,
}

impl Rows<'_> {
    fn push(
        &mut self,
        name: &str,
        kind: &'static str,
        parent: Option<&str>,
        start: usize,
        end: usize,
    ) {
        self.count += 1;
        if self.entries.len() == self.limit || self.budget_truncated {
            return;
        }
        // Reject oversized borrowed names before copying into the JSON result.
        if name.len() + parent.map_or(0, str::len) > self.bytes_left {
            self.budget_truncated = true;
            return;
        }
        let row = serde_json::to_value(Entry {
            path: self.path,
            name,
            kind,
            parent,
            start_line: self.line_starts.partition_point(|&offset| offset <= start),
            end_line: self.line_starts.partition_point(|&offset| offset < end),
            start_byte: start,
            end_byte: end,
        })
        .expect("outline row is serializable");
        let row_bytes =
            response::outline_row_bytes(&row, self.mcp) + usize::from(!self.entries.is_empty());
        if row_bytes > self.bytes_left {
            self.budget_truncated = true;
        } else {
            self.bytes_left -= row_bytes;
            self.entries.push(row);
        }
    }
}

fn supported(path: &Path) -> bool {
    path.extension()
        .and_then(|ext| ext.to_str())
        .is_some_and(|ext| {
            matches!(
                ext.to_ascii_lowercase().as_str(),
                "py" | "js" | "jsx" | "mjs" | "cjs" | "ts" | "tsx" | "mts" | "cts"
            )
        })
}

fn failure(status: &'static str, reason: &'static str) -> Outline {
    Outline {
        status,
        source_coverage: "partial",
        reason: Some(reason),
        entry_count: None,
        entries: Vec::new(),
        entries_omitted: false,
        budget_truncated: None,
    }
}

pub(crate) fn outline(
    root: &Path,
    path: &Path,
    limit: usize,
    budget: Option<u32>,
    mcp: bool,
) -> Outline {
    if supported(path) && !walker::eligible_path(root, path) {
        return failure("unavailable", "source unavailable");
    }
    outline_file(root, path, limit, budget, mcp)
}

pub(crate) fn outline_directory(
    root: &Path,
    path: &Path,
    limit: usize,
    budget: Option<u32>,
    mcp: bool,
) -> Outline {
    // A literal dot selects the root. All other components retain the same
    // containment and hidden-source restrictions as read_source.
    let path = if path == Path::new(".") {
        Path::new("")
    } else {
        path
    };
    if !path.components().all(|component| {
        matches!(component, Component::Normal(name) if !name.to_string_lossy().starts_with('.'))
    }) {
        return failure("unavailable", "source unavailable");
    }
    let target = root.join(path);
    if !target.is_dir() || target.canonicalize().ok().as_deref() != Some(target.as_path()) {
        return failure("unavailable", "source unavailable");
    }
    let Some((paths, mut partial)) = walker::outline_paths(root, path) else {
        return failure("unavailable", "source unavailable");
    };
    let mut entries = Vec::new();
    let mut count = 0;
    let mut bytes_left = byte_budget(budget);
    let mut truncated = false;
    let mut rows_omitted = false;
    for (parsed_files, path) in paths.into_iter().filter(|path| supported(path)).enumerate() {
        if parsed_files == 32 {
            partial = true;
            break;
        }
        // Discovery already applied ignore rules. read_source independently
        // enforces containment, file type and the bounded current snapshot.
        let result = outline_file(root, &path, limit, budget, mcp);
        if result.status != "resolved" {
            partial = true;
            continue;
        }
        count += result.entry_count.unwrap_or(0);
        rows_omitted |= result.entries_omitted;
        for row in result.entries {
            let size = response::outline_row_bytes(&row, mcp) + usize::from(!entries.is_empty());
            if entries.len() == limit || truncated || size > bytes_left {
                rows_omitted = true;
                if size > bytes_left {
                    truncated = true;
                }
                continue;
            }
            bytes_left -= size;
            entries.push(row);
        }
        truncated |= result.budget_truncated.unwrap_or(false);
    }
    Outline {
        status: "resolved",
        source_coverage: if partial || rows_omitted {
            "partial"
        } else {
            "complete"
        },
        reason: partial.then_some("directory coverage incomplete"),
        entry_count: (!partial).then_some(count),
        entries,
        entries_omitted: partial || rows_omitted,
        budget_truncated: truncated.then_some(true),
    }
}

fn outline_file(root: &Path, path: &Path, limit: usize, budget: Option<u32>, mcp: bool) -> Outline {
    if path.to_str().is_none() {
        return failure("unavailable", "source path is not UTF-8");
    }
    let filename = path
        .file_name()
        .and_then(|name| name.to_str())
        .unwrap_or_default()
        .to_ascii_lowercase();
    let extension = Path::new(&filename)
        .extension()
        .and_then(|ext| ext.to_str());
    let syntax = match extension.unwrap_or_default() {
        "py" => None,
        "js" | "jsx" | "mjs" | "cjs" | "ts" | "tsx" | "mts" | "cts" => {
            let Ok(syntax) = SourceType::from_path(filename) else {
                return failure("unsupported", "unsupported outline source");
            };
            Some(syntax)
        }
        _ => return failure("unsupported", "unsupported outline source"),
    };
    let Some(source) = search::read_source(root, path) else {
        return failure("unavailable", "source unavailable");
    };
    let mut rows = Rows {
        path,
        line_starts: std::iter::once(0)
            .chain(source.match_indices('\n').map(|(i, _)| i + 1))
            .collect(),
        entries: Vec::new(),
        limit,
        count: 0,
        bytes_left: byte_budget(budget),
        budget_truncated: false,
        mcp,
    };
    let parsed = crate::declarations::outline(&source, syntax, &mut |name, kind, parent, span| {
        rows.push(name, kind, parent, span.start, span.end);
    });
    if parsed.is_none() {
        return failure("invalid", "unparsable outline source");
    }
    let omitted = rows.count > rows.entries.len();
    Outline {
        status: "resolved",
        source_coverage: if omitted { "partial" } else { "complete" },
        reason: None,
        entry_count: Some(rows.count),
        entries: rows.entries,
        entries_omitted: omitted,
        budget_truncated: rows.budget_truncated.then_some(true),
    }
}
