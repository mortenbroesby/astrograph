use crate::{control_source, search, walker};
use serde_json::{Value, json};
use std::path::Path;

pub(crate) fn read(root: &Path, path: &Path, first: usize, last: usize) -> Value {
    let unresolved = |reason| json!({"status": "unresolved", "reason": reason});
    if first == 0 || last < first {
        return unresolved("expected a positive, ordered line range");
    }
    // Match the default source formats in search. Keep this check before opening
    // the file; range reads do not offer the search include-glob override.
    let supported = path
        .extension()
        .and_then(|ext| ext.to_str())
        .is_some_and(|ext| {
            [
                "js", "jsx", "ts", "tsx", "mjs", "cjs", "mts", "cts", "vue", "svelte", "cs", "fs",
                "fsx", "vb", "razor", "cshtml", "rs", "py", "go", "java", "kt", "kts", "rb", "php",
                "swift", "c", "h", "cpp", "hpp",
            ]
            .iter()
            .any(|value| ext.eq_ignore_ascii_case(value))
        });
    if !supported || !walker::eligible_path(root, path) {
        return unresolved("source unavailable");
    }
    let Some(source) = search::read_source(root, path) else {
        return unresolved("source unavailable");
    };
    let mut lines = source.split_inclusive('\n');
    let start: usize = lines.by_ref().take(first - 1).map(str::len).sum();
    let mut end = start;
    for _ in first..=last {
        let Some(line) = lines.next() else {
            return unresolved("line range exceeds source");
        };
        end += line.len();
        if end - start > search::MAX_EXCERPT {
            return unresolved("range exceeds source excerpt limit");
        }
    }
    let mut value = json!({
        "status": "current",
        "path": path,
        "start_line": first,
        "end_line": last,
        "start_byte": start,
        "end_byte": end,
        "excerpt": &source[start..end],
    });
    let connections = control_source::range_connections(root, path, &source, start..end);
    if !connections.is_empty() {
        value["verified_handlers"] = json!(connections);
    }
    value
}
