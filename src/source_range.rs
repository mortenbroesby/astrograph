use crate::{control_source, search, walker};
use globset::GlobMatcher;
use serde_json::{Value, json};
use std::path::Path;

/// A half-open byte range into the source snapshot that produced it.
///
/// Keeping this type local avoids coupling source evidence to a parser crate;
/// callers still derive both endpoints from the same UTF-8 bytes.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub(crate) struct ByteSpan {
    pub(crate) start: u32,
    pub(crate) end: u32,
}

impl ByteSpan {
    pub(crate) const fn new(start: u32, end: u32) -> Self {
        Self { start, end }
    }

    pub(crate) fn source_text(self, source: &str) -> &str {
        &source[self.start as usize..self.end as usize]
    }

    pub(crate) const fn size(self) -> u32 {
        self.end - self.start
    }
}

pub(crate) fn read(
    root: &Path,
    path: &Path,
    first: usize,
    last: usize,
    include: Option<&GlobMatcher>,
    base_fits: impl Fn(&Value) -> bool,
) -> Value {
    let unresolved = |reason| json!({"status": "unresolved", "reason": reason});
    if first == 0 || last < first {
        return unresolved("expected a positive, ordered line range");
    }
    if include.is_some_and(|pattern| !pattern.is_match(path)) {
        return unresolved("source unavailable");
    }
    // Match the default source formats in search. An explicit include selects
    // additional text formats, but does not bypass the path eligibility check.
    let supported = path
        .extension()
        .and_then(|ext| ext.to_str())
        .is_some_and(|ext| {
            [
                "js", "jsx", "ts", "tsx", "mjs", "cjs", "mts", "cts", "vue", "svelte", "cs", "fs",
                "fsx", "vb", "razor", "cshtml", "rs", "py", "go", "java", "kt", "kts", "rb", "php",
                "swift", "c", "h", "cpp", "hpp", "zig",
            ]
            .iter()
            .any(|value| ext.eq_ignore_ascii_case(value))
        });
    if (include.is_none() && !supported) || !walker::eligible_path(root, path) {
        return unresolved("source unavailable");
    }
    let Some(source) = search::read_source(root, path) else {
        return unresolved("source unavailable");
    };
    let mut lines = source.split_inclusive('\n');
    let start: usize = lines.by_ref().take(first - 1).map(str::len).sum();
    let mut end = start;
    let rejected = |reason, next_line| {
        let mut value = unresolved(reason);
        // Only complete lines accepted from this snapshot form a retry. Keep
        // source and handler evidence withheld until the caller requests it.
        if next_line > first {
            value["retry_range"] = json!({"start_line": first, "end_line": next_line - 1});
        }
        value
    };
    for next_line in first..=last {
        let Some(line) = lines.next() else {
            return rejected("line range exceeds source", next_line);
        };
        end += line.len();
        if end - start > search::MAX_EXCERPT {
            return rejected("range exceeds source excerpt limit", next_line);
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
    // Relationship analysis can open and parse the caller and its destinations.
    // Admit the exact source through the adapter's real encoder first; the
    // response layer will perform the same check again after enrichment.
    if base_fits(&value) {
        let connections = control_source::range_connections(root, path, &source, start..end);
        if !connections.is_empty() {
            value["verified_handlers"] = json!(connections);
        }
    }
    value
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn oversized_base_does_not_parse_optional_relationships() -> std::io::Result<()> {
        let root = std::env::temp_dir().join(format!(
            "astrograph-source-range-budget-{}",
            std::process::id()
        ));
        std::fs::create_dir(&root)?;
        std::fs::create_dir(root.join(".git"))?;
        let root = root.canonicalize()?;
        let path = Path::new("panel.tsx");
        let source = format!(
            "import {{ controls }} from './active';\n// {}\nfunction Panel() {{ const ui = controls(); return <button onClick={{() => ui.act()}}/>; }}\n",
            "x".repeat(400)
        );
        std::fs::write(
            root.join("active.ts"),
            "export function controls() { return { act }; }",
        )?;
        std::fs::write(root.join(path), source)?;

        crate::local_import::reset_test_parse_counts();
        let value = read(&root, path, 1, 3, None, |value| {
            crate::response::fits(value, Some(320))
        });

        assert_eq!(value["status"], "current");
        assert_eq!(crate::local_import::test_parse_count(path), 0);

        crate::local_import::reset_test_parse_counts();
        let value = read(&root, path, 1, 3, None, |value| {
            crate::response::fits(
                &json!({"content":[{"type":"text","text":value.to_string()}]}),
                Some(320),
            )
        });
        assert_eq!(value["status"], "current");
        assert_eq!(crate::local_import::test_parse_count(path), 0);
        std::fs::remove_dir_all(root)?;
        Ok(())
    }
}
