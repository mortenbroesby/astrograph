use crate::search::{Hit, SearchResult};
use serde_json::{Value, json};
use std::io;

// Fits an empty hit array together with both the partial-coverage and truncation notices.
pub(super) const MIN_RESULT_BYTES: u32 = 320;

// Compact JSON has already escaped control characters. Embedding it in
// MCP text adds one backslash per quote or backslash in the serializer output.
fn json_len(value: &Value, escaped: bool) -> usize {
    struct Counter {
        bytes: usize,
        escaped: bool,
    }
    impl io::Write for Counter {
        fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
            self.bytes += bytes.len();
            if self.escaped {
                self.bytes += bytes.iter().filter(|&&b| matches!(b, b'"' | b'\\')).count();
            }
            Ok(bytes.len())
        }
        fn flush(&mut self) -> io::Result<()> {
            Ok(())
        }
    }
    let mut counter = Counter { bytes: 0, escaped };
    serde_json::to_writer(&mut counter, value).expect("JSON value is serializable");
    counter.bytes
}

pub(crate) fn rendered_len(value: &Value, mcp: bool) -> usize {
    const ENVELOPE: usize = r#"{"content":[{"type":"text","text":""}]}"#.len();
    json_len(value, mcp) + if mcp { ENVELOPE } else { 0 }
}

pub(crate) fn fits(result: &Value, max_bytes: Option<u32>) -> bool {
    max_bytes.is_none_or(|budget| json_len(result, false) <= budget as usize)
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
    // The frozen compact table has no owner column. Preserve Python owners
    // by falling back to JSON rather than silently dropping disambiguation.
    if rows.iter().any(|row| row.get("parent").is_some()) {
        return None;
    }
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

fn search_row(hit: &Hit) -> Value {
    json!({
        "path": hit.path,
        "start_line": hit.first,
        "end_line": hit.last,
        "start_byte": hit.bytes.start,
        "end_byte": hit.bytes.end,
    })
}

fn bounded_hits(
    search: SearchResult,
    max_bytes: Option<u32>,
    mut store: Option<&mut crate::selection::Store>,
    render: impl Fn(&[Value], &Value) -> Value,
) -> Value {
    // Size real handles now, but retain only those in the final ranked prefix.
    let mut pending = Vec::new();
    let mut rows: Vec<_> = search
        .hits
        .into_iter()
        .enumerate()
        .map(|(index, mut hit)| {
            let mut row = search_row(&hit);
            if let Some(parent) = search
                .declaration_parents
                .get(&hit.path)
                .and_then(|parents| parents.get(&hit.bytes.start))
            {
                row["parent"] = json!(parent);
            }
            if let (Some(store), Some(snapshot)) = (store.as_deref_mut(), hit.snapshot.take()) {
                let entry = store.prepare(&hit, snapshot);
                row["handle"] = json!(entry.0);
                pending.push((index, entry));
            } else {
                row["excerpt"] = json!(hit.text);
            }
            row
        })
        .collect();
    let mut metadata =
        json!({"source_coverage": if search.partial { "partial" } else { "complete" }});
    if search.occurrences_omitted {
        metadata["occurrences_omitted"] = json!(true);
    }
    if let Some(count) = search.declaration_matches.filter(|_| !search.partial) {
        metadata["match_count"] = json!(count);
    }
    let mut result = loop {
        if search
            .declaration_matches
            .is_some_and(|count| count > rows.len())
        {
            metadata["hits_omitted"] = json!(true);
        }
        let result = render(&rows, &metadata);
        if fits(&result, max_bytes) || rows.is_empty() {
            break result;
        }
        rows.pop();
        metadata["budget_truncated"] = json!(true);
    };
    // Size each improvement against the already fitting prefix using the real
    // adapter. A fuller excerpt must never displace a ranked source row.
    for (index, hit) in search.preferred_excerpts {
        let Some(row) = rows.get_mut(index) else {
            break;
        };
        let mut preferred = search_row(&hit);
        preferred["excerpt"] = json!(hit.text);
        let original = std::mem::replace(row, preferred);
        let improved = render(&rows, &metadata);
        if fits(&improved, max_bytes) {
            result = improved;
        } else {
            rows[index] = original;
        }
    }
    if let Some(store) = store {
        for (index, entry) in pending {
            if rows.get(index).and_then(|row| row.get("handle")).is_some() {
                store.commit(entry);
            }
        }
    }
    result
}

pub(super) fn direct_search_result(search: SearchResult, max_bytes: Option<u32>) -> Value {
    bounded_hits(search, max_bytes, None, |rows, metadata| {
        let mut result = metadata.clone();
        result["hits"] = json!(rows);
        result
    })
}

#[cfg(test)]
pub(super) fn search_result(
    search: SearchResult,
    max_bytes: Option<u32>,
    store: &mut crate::selection::Store,
    format: Format,
    filtered: bool,
) -> Value {
    continued_search_result(search, max_bytes, store, format, filtered, &[], None)
}

pub(super) fn filtered_complete_miss(search: &SearchResult, filtered: bool) -> bool {
    filtered && !search.partial && search.hits.is_empty()
}

pub(super) fn continued_search_result(
    search: SearchResult,
    max_bytes: Option<u32>,
    store: &mut crate::selection::Store,
    format: Format,
    filtered: bool,
    continuations: &[Vec<Value>],
    retry: Option<&Value>,
) -> Value {
    let suggest_retry = filtered_complete_miss(&search, filtered);
    let partial = search.partial;
    bounded_hits(search, max_bytes, Some(store), |rows, metadata| {
        let render = |text: String, field: &str, hits: Value| {
            let mut structured = metadata.clone();
            structured[field] = hits;
            let mut actions: Vec<_> = continuations
                .iter()
                .take(rows.len())
                .enumerate()
                .flat_map(|(index, actions)| {
                    actions.iter().map(move |action| {
                        let mut action = action.clone();
                        action["hit_index"] = json!(index);
                        action
                    })
                })
                .collect();
            if let Some(retry) = retry {
                actions.push(retry.clone());
            }
            if !actions.is_empty() {
                structured["continuations"] = json!(actions);
            }
            let mut content = vec![json!({"type":"text","text":text})];
            if partial {
                content.push(json!({"type":"text","text":"Source coverage is partial: some sources could not be searched or verified."}));
            }
            if metadata.get("budget_truncated").is_some() {
                content.push(
                    json!({"type":"text","text":"Results truncated to fit the byte budget."}),
                );
            }
            let mut result = json!({"content":content,"structuredContent":structured});
            // Optional continuations must never displace source evidence or
            // escape the serialized budget, including empty filtered results.
            while !fits(&result, max_bytes) {
                let Some(actions) = result["structuredContent"]
                    .get_mut("continuations")
                    .and_then(Value::as_array_mut)
                else {
                    break;
                };
                if actions.pop().is_none() {
                    break;
                }
                if actions.is_empty() {
                    result["structuredContent"]
                        .as_object_mut()
                        .expect("metadata is an object")
                        .remove("continuations");
                }
                result["structuredContent"]["continuations_omitted"] = json!(true);
            }
            // Even the omission notice is optional: preserve the ordinary
            // source prefix when it fits exactly without continuation metadata.
            if !fits(&result, max_bytes) {
                result["structuredContent"]
                    .as_object_mut()
                    .expect("metadata is an object")
                    .remove("continuations_omitted");
            }
            if suggest_retry {
                let content = result["content"]
                    .as_array_mut()
                    .expect("content is an array");
                content.push(json!({"type":"text","text":"No matches within the filter. To search the rest of the checkout, omit include."}));
                if !fits(&result, max_bytes) {
                    result["content"]
                        .as_array_mut()
                        .expect("content is an array")
                        .pop();
                }
            }
            result
        };
        let json_result = render(
            serde_json::to_string(rows).expect("rows contain only JSON values"),
            "hits",
            json!(rows),
        );
        let compact_result = (!matches!(format, Format::Json))
            .then(|| compact(rows))
            .flatten()
            .map(|text| render(text.clone(), "packed_hits", Value::String(text)));
        match (format, compact_result) {
            (Format::Compact, Some(compact)) if fits(&compact, max_bytes) || !rows.is_empty() => {
                compact
            }
            (Format::Auto, Some(compact))
                if saves_fifteen_percent(
                    json_len(&compact, false),
                    json_len(&json_result, false),
                ) =>
            {
                compact
            }
            _ => json_result,
        }
    })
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

pub(super) fn outline_row_bytes(row: &Value, mcp: bool) -> usize {
    json_len(row, mcp)
}

/// Bound whole rows, including the escaped MCP envelope. Never skip a large row
/// to return a later declaration: the retained outline is always a source prefix.
pub(super) fn outline_result(
    outline: crate::file_outline::Outline,
    budget: Option<u32>,
    mcp: bool,
) -> Value {
    let budget = crate::file_outline::byte_budget(budget);
    let layout_view = outline.layout_view;
    let render = |value: &Value| {
        if mcp {
            json!({"content":[{"type":"text","text":value.to_string()}]})
        } else {
            value.clone()
        }
    };
    let mut value = serde_json::to_value(outline).expect("outline is serializable");
    if rendered_len(&value, mcp) <= budget {
        return render(&value);
    }

    let rows = std::mem::take(
        value["entries"]
            .as_array_mut()
            .expect("outline entries are an array"),
    );
    if !layout_view {
        value["source_coverage"] = json!("partial");
    }
    value["entries_omitted"] = json!(true);
    value["budget_truncated"] = json!(true);
    let mut used = rendered_len(&value, mcp);
    let mut prefix = Vec::new();
    for row in rows {
        used += outline_row_bytes(&row, mcp) + usize::from(!prefix.is_empty());
        if used > budget {
            break;
        }
        prefix.push(row);
    }
    value["entries"] = Value::Array(prefix);
    render(&value)
}

/// Preserve match count and ambiguity while bounding the full adapter envelope.
pub(super) fn declaration_result(
    lookup: crate::declarations::Lookup,
    budget: Option<u32>,
    mcp: bool,
) -> Value {
    let mut value = serde_json::to_value(lookup).expect("declaration evidence is serializable");
    loop {
        let result = if mcp {
            json!({"content":[{"type":"text","text":value.to_string()}]})
        } else {
            value.clone()
        };
        if fits(&result, budget) {
            return result;
        }
        let rows = value["hits"]
            .as_array_mut()
            .expect("lookup hits are an array");
        if rows.pop().is_none() {
            // Fixed metadata is smaller than the minimum accepted budget.
            return result;
        }
        value["budget_truncated"] = json!(true);
        value["hits_omitted"] = json!(true);
    }
}

pub(super) fn evidence_result(value: Value, budget: Option<u32>) -> Value {
    let render = |value: &Value| json!({"content":[{"type":"text","text":value.to_string()}]});
    if value.get("verified_handlers").is_some() {
        return bound_evidence(value, budget, render);
    }
    let full = render(&value);
    if fits(&full, budget) {
        return full;
    }
    let mut value = value;
    if value["status"] == "resolved"
        && value.get("use_site").is_some()
        && value.get("returned_object").is_some()
    {
        // Keep the verified endpoints and exact return together. The destination
        // still identifies the whole declaration, but no longer quotes its body.
        if let Some(destination) = value["destination"].as_object_mut() {
            destination.remove("excerpt");
            destination.insert("excerpt_omitted".into(), json!(true));
        }
        if let Some(returned) = value["returned_object"].as_object_mut() {
            returned.remove("import");
        }
        value["budget_truncated"] = json!(true);
    }
    bound_evidence(value, budget, render)
}

pub(super) fn direct_evidence_result(value: Value, budget: Option<u32>) -> Value {
    bound_evidence(value, budget, Value::clone)
}

// Enrich the already bounded response, with the original rendering as a fallback.
fn cited_evidence(
    mut value: Value,
    controls: &[Option<Value>],
    baseline: Value,
    budget: Option<u32>,
    render: &impl Fn(&Value) -> Value,
) -> Value {
    let parent_path = value["path"].as_str().map(str::to_owned);
    let Some(rows) = value
        .get_mut("verified_handlers")
        .and_then(Value::as_array_mut)
    else {
        return baseline;
    };
    if rows.is_empty() {
        return baseline;
    }
    for row in rows {
        let mut labels = serde_json::Map::new();
        for key in [
            "handler",
            "local_binding",
            "import",
            "return",
            "member_target",
        ] {
            let Some(endpoint) = row.get(key) else {
                continue;
            };
            let path = if matches!(key, "handler" | "local_binding") {
                parent_path.as_deref()
            } else {
                endpoint["path"].as_str()
            };
            if let (Some(path), Some(first), Some(last)) = (
                path,
                endpoint["start_line"].as_u64(),
                endpoint["end_line"].as_u64(),
            ) {
                let label = if first == last {
                    format!("{path}:{first}")
                } else {
                    format!("{path}:{first}-{last}")
                };
                labels.insert(key.to_owned(), json!(label));
            }
        }
        row["citations"] = Value::Object(labels);
    }
    let full = render(&value);
    if fits(&full, budget) {
        // The extra label must fit in addition to the complete old response.
        let mut added = false;
        for (row, label) in value["verified_handlers"]
            .as_array_mut()
            .expect("verified handlers are an array")
            .iter_mut()
            .zip(controls)
        {
            if let Some(label) = label {
                row["citations"]["control"] = label.clone();
                added = true;
            }
        }
        if added {
            let enriched = render(&value);
            if fits(&enriched, budget) {
                return enriched;
            }
        }
        return full;
    }
    for row in value["verified_handlers"]
        .as_array_mut()
        .expect("verified handlers are an array")
    {
        row["citations"]
            .as_object_mut()
            .expect("citations are an object")
            .retain(|key, _| key == "return");
    }
    let returns = render(&value);
    if fits(&returns, budget) {
        returns
    } else {
        baseline
    }
}

fn bound_evidence(
    mut value: Value,
    budget: Option<u32>,
    render: impl Fn(&Value) -> Value,
) -> Value {
    // Keep the new labels outside the previously bounded wire shape.
    let controls: Vec<_> = value
        .get_mut("verified_handlers")
        .and_then(Value::as_array_mut)
        .map(|rows| {
            rows.iter_mut()
                .map(|row| row.as_object_mut()?.remove("control"))
                .collect()
        })
        .unwrap_or_default();
    let result = render(&value);
    if fits(&result, budget) {
        return cited_evidence(value, &controls, result, budget, &render);
    }
    // Optional member navigation must never displace a previously fitting connection.
    if let Some(handlers) = value
        .get_mut("verified_handlers")
        .and_then(Value::as_array_mut)
    {
        let mut removed = false;
        for fields in handlers.iter_mut().filter_map(Value::as_object_mut) {
            removed |= fields.remove("member_target").is_some();
        }
        if removed {
            let result = render(&value);
            if fits(&result, budget) {
                return cited_evidence(value, &controls, result, budget, &render);
            }
        }
    }
    while let Some(handlers) = value
        .get_mut("verified_handlers")
        .and_then(Value::as_array_mut)
    {
        handlers.pop();
        let retained = !handlers.is_empty();
        if !retained {
            value
                .as_object_mut()
                .expect("range evidence is an object")
                .remove("verified_handlers");
        }
        let range = render(&value);
        if fits(&range, budget) {
            if retained {
                value["verified_handlers_omitted"] = json!(true);
                let marked = render(&value);
                if fits(&marked, budget) {
                    return cited_evidence(value, &controls, marked, budget, &render);
                }
            }
            value
                .as_object_mut()
                .expect("range evidence is an object")
                .remove("verified_handlers_omitted");
            return cited_evidence(value, &controls, range, budget, &render);
        }
    }
    let mut rejected = json!({"status":"unresolved","reason":"result exceeds byte budget","budget_truncated":true});
    if let Some(retry) = source_retry_range(&value, budget, &render) {
        rejected["retry_range"] = retry;
    }
    render(&rejected)
}

fn source_retry_range(
    value: &Value,
    budget: Option<u32>,
    render: &impl Fn(&Value) -> Value,
) -> Option<Value> {
    if value["status"] != "current" {
        return None;
    }
    let excerpt = value["excerpt"].as_str()?;
    let first = value["start_line"].as_u64()?;
    let start = value["start_byte"].as_u64()?;
    let mut prefix = value.clone();
    // The full range already failed without optional handler evidence. Test
    // whole-line prefixes from that same snapshot with this adapter's encoder;
    // no disk reread or raw-byte estimate can determine the encoded boundary.
    let line_ends: Vec<_> = excerpt
        .split_inclusive('\n')
        .scan(0, |end, line| {
            *end += line.len();
            Some(*end)
        })
        .enumerate()
        .collect();
    // Appending source and advancing the numeric end coordinates cannot
    // shrink the response, so only logarithmically many probes need encoding.
    let fitting = line_ends.partition_point(|&(index, end)| {
        prefix["excerpt"] = json!(&excerpt[..end]);
        prefix["end_byte"] = json!(start + end as u64);
        prefix["end_line"] = json!(first + index as u64);
        fits(&render(&prefix), budget)
    });
    (fitting != 0).then(|| json!({"start_line":first,"end_line":first + fitting as u64 - 1}))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn counted_json_matches_wire_with_unicode_and_escapes() {
        let value = serde_json::json!({"controls":(0..=31).map(char::from).collect::<String>(),"text":"é\n\"\\\t", "rows":[{"x":"β"}]});
        for mcp in [false, true] {
            let wire = if mcp {
                serde_json::json!({"content":[{"type":"text","text":value.to_string()}]})
            } else {
                value.clone()
            };
            let exact = wire.to_string().len();
            assert_eq!(super::rendered_len(&value, mcp), exact);
            assert!(super::fits(&wire, Some(exact as u32)));
            assert!(!super::fits(&wire, Some(exact as u32 - 1)));
        }
    }

    #[test]
    fn source_retry_uses_bounded_serialization_probes() {
        let value = json!({
            "status":"current", "path":"dense.ts", "start_line":1, "end_line":4096,
            "start_byte":0, "end_byte":4096, "excerpt":"\n".repeat(4096)
        });
        let calls = std::cell::Cell::new(0);
        let retry = source_retry_range(&value, Some(4096), &|prefix| {
            calls.set(calls.get() + 1);
            prefix.clone()
        })
        .expect("at least one line fits");
        assert!(retry["end_line"].as_u64().unwrap() < 4096);
        assert!(calls.get() <= 13, "serialized {} prefixes", calls.get());
    }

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
    fn direct_search_budget_preserves_partial_coverage_and_omissions() {
        let search = || {
            let text = "🍐".repeat(100);
            SearchResult {
                declaration_parents: Default::default(),
                preferred_excerpts: Default::default(),
                hits: vec![crate::search::Hit {
                    matched: Vec::new(),
                    snapshot: None,
                    path: "fruit.ts".into(),
                    first: 1,
                    last: 1,
                    bytes: 0..text.len(),
                    text,
                }],
                partial: true,
                declaration_matches: None,
                occurrences_omitted: true,
            }
        };
        let full = direct_search_result(search(), None);
        let exact = full.to_string().len() as u32;
        assert!(exact > MIN_RESULT_BYTES);
        assert_eq!(full["hits"][0]["end_byte"], 400);
        assert_eq!(direct_search_result(search(), Some(exact)), full);
        assert_eq!(
            direct_search_result(search(), Some(exact - 1)),
            json!({"hits":[], "source_coverage":"partial", "occurrences_omitted":true, "budget_truncated":true})
        );
    }

    #[test]
    fn search_structured_result_retains_the_same_evidence_as_text() {
        let search = || {
            let text = "🍐, \"quoted\"\r\nnext\n".repeat(12);
            SearchResult {
                declaration_parents: Default::default(),
                preferred_excerpts: Default::default(),
                hits: vec![crate::search::Hit {
                    matched: Vec::new(),
                    snapshot: None,
                    path: "fruit.ts".into(),
                    first: 1,
                    last: 24,
                    bytes: 0..text.len(),
                    text,
                }],
                partial: true,
                declaration_matches: None,
                occurrences_omitted: true,
            }
        };
        let mut selections = crate::selection::Store::default();
        let full = search_result(search(), None, &mut selections, Format::Json, false);
        let text_hits: Value =
            serde_json::from_str(full["content"][0]["text"].as_str().unwrap()).unwrap();
        assert_eq!(text_hits.as_array().unwrap().len(), 1);
        assert_eq!(full["structuredContent"]["hits"], text_hits);
        assert_eq!(full["structuredContent"]["source_coverage"], "partial");
        assert_eq!(full["structuredContent"]["occurrences_omitted"], true);

        let exact = full.to_string().len() as u32;
        assert_eq!(
            search_result(search(), Some(exact), &mut selections, Format::Json, false),
            full
        );
        let shortened = search_result(
            search(),
            Some(exact - 1),
            &mut selections,
            Format::Json,
            false,
        );
        assert_eq!(shortened["structuredContent"]["hits"], json!([]));
        assert_eq!(shortened["structuredContent"]["budget_truncated"], true);
        assert!(fits(&shortened, Some(exact - 1)));
    }

    #[test]
    fn fuller_search_evidence_preserves_the_fitting_ranked_rows() {
        let hit = |path: &str, first, text: String| Hit {
            matched: Vec::new(),
            snapshot: None,
            path: path.into(),
            first,
            last: first,
            bytes: first - 1..first - 1 + text.len(),
            text,
        };
        let search = |improve| {
            let mut search = SearchResult {
                declaration_parents: Default::default(),
                hits: vec![
                    hit("a.ts", 1, "overload".to_owned()),
                    hit("b.ts", 1, "other".repeat(45)),
                ],
                preferred_excerpts: Default::default(),
                partial: false,
                declaration_matches: None,
                occurrences_omitted: false,
            };
            if improve {
                search
                    .preferred_excerpts
                    .insert(0, hit("a.ts", 2, "🍐\"".repeat(40)));
            }
            search
        };
        let direct = direct_search_result(search(false), None);
        let budget = Some(direct.to_string().len() as u32);
        assert_eq!(direct_search_result(search(true), budget), direct);
        assert_eq!(
            direct_search_result(search(true), None)["hits"][0]["start_line"],
            2
        );

        for format in [Format::Json, Format::Compact, Format::Auto] {
            let render = |improve, budget| {
                search_result(
                    search(improve),
                    budget,
                    &mut crate::selection::Store::default(),
                    format,
                    false,
                )
            };
            let baseline = render(false, None);
            let budget = Some(baseline.to_string().len() as u32);
            assert_eq!(render(true, budget), baseline);
            let improved = render(true, None);
            assert_ne!(improved, baseline);
            assert_eq!(
                render(true, Some(improved.to_string().len() as u32)),
                improved
            );
        }
    }

    #[test]
    fn direct_import_budget_counts_raw_utf8_and_json_escapes() {
        let resolved = json!({"status":"resolved","excerpt":"🍐\n\"".repeat(60)});
        let exact = resolved.to_string().len() as u32;
        assert!(exact > MIN_RESULT_BYTES);
        assert_eq!(
            direct_evidence_result(resolved.clone(), Some(exact)),
            resolved
        );
        let omitted = json!({"status":"unresolved","reason":"result exceeds byte budget","budget_truncated":true});
        assert_eq!(
            direct_evidence_result(resolved.clone(), Some(exact - 1)),
            omitted
        );
        // MCP includes the content envelope and its escaping in the same budget.
        let wrapped = evidence_result(resolved, Some(exact));
        assert_eq!(wrapped["content"][0]["text"], omitted.to_string());
    }

    #[test]
    fn empty_filtered_search_suggests_retry_within_budget() {
        let empty = || SearchResult {
            declaration_parents: Default::default(),
            hits: Vec::new(),
            preferred_excerpts: Default::default(),
            partial: false,
            declaration_matches: None,
            occurrences_omitted: false,
        };
        let mut store = crate::selection::Store::default();
        for budget in [None, Some(MIN_RESULT_BYTES)] {
            let result = search_result(empty(), budget, &mut store, Format::Json, true);
            assert_eq!(result["structuredContent"]["hits"], json!([]));
            assert!(
                result["content"][1]["text"]
                    .as_str()
                    .is_some_and(|s| s.contains("omit include"))
            );
            assert!(fits(&result, budget));
        }
        let plain = search_result(empty(), None, &mut store, Format::Json, false);
        assert_eq!(plain["content"].as_array().map(Vec::len), Some(1));
    }

    #[test]
    fn discovery_error_shortens_oversized_diagnostics() {
        let error = io::Error::other("x".repeat(2048));
        let result = discovery_error(&error, Some(MIN_RESULT_BYTES));
        assert_eq!(result["isError"], true);
        assert!(result.to_string().len() <= MIN_RESULT_BYTES as usize);
    }
}
