use crate::search::SearchResult;
use serde_json::{Value, json};
use std::io;

// Fits an empty hit array together with both the partial-coverage and truncation notices.
pub(super) const MIN_RESULT_BYTES: u32 = 320;

fn fits(result: &Value, max_bytes: Option<u32>) -> bool {
    max_bytes.is_none_or(|budget| result.to_string().len() <= budget as usize)
}

pub(super) fn search_result(
    search: SearchResult,
    max_bytes: Option<u32>,
    store: &mut crate::selection::Store,
) -> Value {
    let mut rows: Vec<_> = search
        .hits
        .into_iter()
        .map(|mut hit| {
            let mut row = json!({
                "path": hit.path,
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
        if truncated {
            metadata["budget_truncated"] = json!(true);
            content.push(json!({"type":"text","text":"Results truncated to fit the byte budget."}));
        }
        let result = json!({"content":content,"structuredContent":metadata});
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
    fn discovery_error_shortens_oversized_diagnostics() {
        let error = io::Error::other("x".repeat(2048));
        let result = discovery_error(&error, Some(MIN_RESULT_BYTES));
        assert_eq!(result["isError"], true);
        assert!(result.to_string().len() <= MIN_RESULT_BYTES as usize);
    }
}
