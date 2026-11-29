use crate::search::SearchResult;
use serde_json::{Value, json};
use std::{borrow::Cow, io, path::Path};

/// Serialize repository-relative paths consistently across native hosts.
pub(super) fn citation_path(path: &Path) -> Cow<'_, str> {
    let text = path
        .to_str()
        .expect("hit paths have already been checked for UTF-8");
    #[cfg(windows)]
    if text.contains('\\') {
        return Cow::Owned(text.replace('\\', "/"));
    }
    Cow::Borrowed(text)
}

// Fits an empty hit array together with both the partial-coverage and truncation notices.
pub(super) const MIN_RESULT_BYTES: u32 = 320;

fn fits(result: &Value, max_bytes: Option<u32>) -> bool {
    max_bytes.is_none_or(|budget| result.to_string().len() <= budget as usize)
}

#[derive(Clone, Copy)]
pub(super) enum Format {
    Json,
    Compact,
    Auto,
}

// The pinned gen1 decoder treats empty table cells as null. Its section parser
// also treats several Unicode characters as line breaks. Fail open for those
// shapes rather than changing source bytes.
fn compact(rows: &[Value]) -> Option<String> {
    let selection = rows.first().is_some_and(|row| row.get("handle").is_some());
    let value_key = if selection { "handle" } else { "excerpt" };
    let mut output = format!(
        "#MUNCH/1 tool=search_code enc=gen1\n\n__tables=t:hits:path|start_line|end_line|start_byte|end_byte|{value_key}:str|int|int|int|int|str\n"
    );
    if !rows.is_empty() {
        output.push('\n');
    }
    for row in rows {
        let mut fields = Vec::new();
        for key in [
            "path",
            "start_line",
            "end_line",
            "start_byte",
            "end_byte",
            value_key,
        ] {
            let value = &row[key];
            let cell = if let Some(s) = value.as_str() {
                if s.is_empty()
                    || s.chars().any(|c| {
                        matches!(
                            c,
                            '\u{b}' | '\u{c}' | '\u{1c}'
                                ..='\u{1e}' | '\u{85}' | '\u{2028}' | '\u{2029}'
                        )
                    })
                {
                    return None;
                }
                if s.starts_with('@') {
                    format!("@{s}")
                } else {
                    s.to_owned()
                }
            } else {
                value.as_u64()?.to_string()
            };
            if cell.contains([',', '"', '\r', '\n']) {
                fields.push(format!("\"{}\"", cell.replace('"', "\"\"")));
            } else {
                fields.push(cell);
            }
        }
        output.push_str("t,");
        output.push_str(&fields.join(","));
        output.push('\n');
    }
    Some(output)
}

fn saves_fifteen_percent(compact_bytes: usize, json_bytes: usize) -> bool {
    // Division avoids overflowing the multiplication on very large results.
    let required_saving = json_bytes / 100 * 15 + (json_bytes % 100 * 15).div_ceil(100);
    compact_bytes <= json_bytes - required_saving
}

pub(super) fn search_result(
    search: SearchResult,
    max_bytes: Option<u32>,
    store: &mut crate::selection::Store,
    format: Format,
) -> Value {
    let mut rows: Vec<_> = search
        .hits
        .into_iter()
        .map(|mut hit| {
            let mut row = json!({
                "path": citation_path(&hit.path),
                "start_line": hit.first,
                "end_line": hit.last,
                "start_byte": hit.bytes.start,
                "end_byte": hit.bytes.end,
            });
            if let Some(snapshot) = hit.snapshot.take() {
                row["handle"] = json!(store.remember(&hit, snapshot));
            } else {
                row["excerpt"] = json!(hit.text);
            }
            row
        })
        .collect();
    let mut truncated = false;
    loop {
        let text = serde_json::to_string(&rows).expect("rows contain only JSON values");
        let mut content = vec![json!({"type":"text","text":text})];
        let coverage = if search.partial {
            content.push(json!({"type":"text","text":"Source coverage is partial: some sources could not be searched or verified."}));
            "partial"
        } else {
            "complete"
        };
        let mut metadata = json!({"source_coverage":coverage});
        if search.occurrences_omitted {
            metadata["occurrences_omitted"] = json!(true);
        }
        if truncated {
            metadata["budget_truncated"] = json!(true);
            content.push(json!({"type":"text","text":"Results truncated to fit the byte budget."}));
        }
        let json_result = json!({"content":content,"structuredContent":metadata});
        let compact_result = (!matches!(format, Format::Json))
            .then(|| compact(&rows))
            .flatten()
            .map(|text| {
                let mut result = json_result.clone();
                result["content"][0]["text"] = json!(text);
                result
            });
        let result = match (format, compact_result) {
            (Format::Compact, Some(compact)) if fits(&compact, max_bytes) || !rows.is_empty() => {
                compact
            }
            (Format::Auto, Some(compact))
                if saves_fifteen_percent(
                    compact.to_string().len(),
                    json_result.to_string().len(),
                ) =>
            {
                compact
            }
            _ => json_result,
        };
        if fits(&result, max_bytes) || rows.is_empty() {
            return result;
        }
        rows.pop();
        truncated = true;
    }
}

pub(super) fn discovery_error(error: &io::Error, max_bytes: Option<u32>) -> Value {
    let tool_error =
        |message: &str| json!({"isError":true,"content":[{"type":"text","text":message}]});
    let result = tool_error(&format!("Source discovery failed: {error}"));
    if fits(&result, max_bytes) {
        result
    } else {
        tool_error("Source discovery failed.")
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn auto_threshold_includes_exactly_fifteen_percent() {
        assert!(saves_fifteen_percent(85, 100));
        assert!(!saves_fifteen_percent(86, 100));
        assert!(saves_fifteen_percent(84, 99));
        assert!(!saves_fifteen_percent(85, 99));
    }

    #[test]
    fn compact_rejects_empty_and_unusual_line_separators() {
        let row = |text| json!({"path":"a.ts","start_line":1,"end_line":1,"start_byte":0,"end_byte":1,"excerpt":text});
        assert!(compact(&[row("")]).is_none());
        assert!(compact(&[row("a\u{2028}b")]).is_none());
        assert!(compact(&[row("🍐, \"quoted\"\n\nnext\n")]).is_some());
    }

    #[test]
    fn discovery_error_shortens_oversized_diagnostics() {
        let error = io::Error::other("x".repeat(2048));
        let result = discovery_error(&error, Some(MIN_RESULT_BYTES));
        assert_eq!(result["isError"], true);
        assert!(result.to_string().len() <= MIN_RESULT_BYTES as usize);
    }
}
