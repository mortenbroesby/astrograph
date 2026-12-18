//! Live identifier references, using the hierarchy's bounded binding analysis.
use crate::{call_hierarchy, response};
use serde_json::{Value, json};
use std::path::Path;

pub(crate) const PARTIAL_GUIDANCE: &str = "Search for the symbol with search --include in likely source directories and inspect each binding. Missing rows do not prove absence.";
pub(crate) const BUDGET_GUIDANCE: &str =
    "Increase max_result_bytes or use search --include and inspect bindings.";

pub(crate) const LIMITS: &[&str] = &[
    "JS/TS named function bindings; exact lexical reads and writes, excluding declarations, properties and uses of separate alias bindings",
    "Direct relative named imports, one explicit relative TypeScript named re-export and verified literal local workspace exports; no default/namespace imports, CommonJS or external package resolution",
    "Unsupported, invalid and eval/with-containing files are skipped; no runtime execution proof",
    "Ignore rules and live source checks; 512 KiB per file, 2000 eligible files, 16 MiB total source; shared 16 million AST visits and hierarchy import and candidate budgets",
    "At most 1000 complete rows and 512 KiB retained serialized row bytes; byte limits return a deterministic path/source-ordered prefix with partial coverage",
];

pub(crate) fn lookup(root: &Path, args: &Value, mcp: bool) -> Result<Value, String> {
    lookup_with_session(root, args, mcp, None, None)
}

pub(crate) fn lookup_with_session(
    root: &Path,
    args: &Value,
    mcp: bool,
    session: Option<&mut call_hierarchy::exclusions::Session>,
    method_session: Option<&mut crate::compiler_references::MethodSession>,
) -> Result<Value, String> {
    let object = args.as_object().ok_or("expected arguments object")?;
    if object
        .keys()
        .any(|key| !["repo", "symbol_id", "max_result_bytes", "prepared"].contains(&key.as_str()))
    {
        return Err("unknown reference argument".into());
    }
    let budget = args
        .get("max_result_bytes")
        .map(|value| {
            value
                .as_u64()
                .and_then(|n| u32::try_from(n).ok())
                .filter(|&n| n >= response::MIN_RESULT_BYTES)
                .ok_or("invalid max_result_bytes")
        })
        .transpose()?
        .unwrap_or(16384)
        .min(1024 * 1024) as usize;
    let symbol = args
        .get("symbol_id")
        .and_then(Value::as_str)
        .ok_or("expected symbol_id")?;
    let prepared = args
        .get("prepared")
        .map(|value| value.as_str().ok_or("expected preparation path"))
        .transpose()?;
    if let Some(prepared) = prepared {
        return Ok(bound(
            crate::compiler_references::lookup_with_session(root, symbol, prepared, method_session),
            budget,
            mcp,
            false,
        ));
    }
    if symbol.split_once("::").is_some_and(|(path, _)| {
        Path::new(path)
            .extension()
            .is_some_and(|ext| ext.eq_ignore_ascii_case("cs"))
    }) {
        let unavailable = crate::compiler_references::unavailable(
            "C# references require explicit prepared project evidence",
        );
        return Ok(bound(unavailable, budget, mcp, false));
    }
    let selection = json!({"repo": args["repo"], "symbol_id": args["symbol_id"]});
    let mut value = call_hierarchy::reference_lookup(root, &selection, session)?;
    if value["coverage"] == "partial" {
        if value["coverage_reason"].is_null() {
            value["coverage_reason"] = json!(if value["references_omitted"] == true {
                "reference evidence exceeds retention limits"
            } else {
                "some imports or files are unsupported or unavailable"
            });
        }
        value["next_step"] = json!(PARTIAL_GUIDANCE);
    }
    Ok(bound(value, budget, mcp, true))
}

// Count the complete serialized adapter result, including MCP escaping.
fn bound(mut value: Value, budget: usize, mcp: bool, js_ts: bool) -> Value {
    let render = |value: &Value| {
        if mcp {
            json!({"content":[{"type":"text","text":value.to_string()}]})
        } else {
            value.clone()
        }
    };
    if render(&value).to_string().len() <= budget {
        return render(&value);
    }
    if js_ts {
        call_hierarchy::coverage::omit_examples(&mut value);
        if render(&value).to_string().len() <= budget {
            return render(&value);
        }
    }
    let rows = std::mem::take(
        value["references"]
            .as_array_mut()
            .expect("reference rows are an array"),
    );
    if js_ts && value["coverage_reason"].is_null() {
        value["coverage_reason"] = json!("reference evidence exceeds result budget");
    }
    value["coverage"] = json!("partial");
    value["references_omitted"] = json!(true);
    value["budget_truncated"] = json!(true);
    value["reference_count"] = json!(0);
    if js_ts {
        value["next_step"] = json!(BUDGET_GUIDANCE);
    }
    // When the selected declaration or metadata cannot fit, keep the explicit
    // partial result. Do not retain coordinates with a shortened excerpt.
    if render(&value).to_string().len() > budget {
        let scan_reason = value["coverage_reason"].take();
        let omitted = value["diagnostic_paths_omitted"] == true;
        value = json!({"status":"resolved", "coverage":"partial", "references":[],
            "reference_count":0, "references_omitted":true, "budget_truncated":true,
            "reason":"reference evidence exceeds result budget; retry with a larger max_result_bytes"});
        if js_ts {
            value["reason"] = scan_reason;
            value["next_step"] = json!("Raise max_result_bytes or inspect search --include");
            if crate::response::rendered_len(&value, mcp) > budget {
                value["next_step"] = json!("search --include");
            }
            if omitted {
                call_hierarchy::coverage::mark_compact_omission(&mut value, budget, mcp);
            }
        }
    }
    let mut prefix = Vec::new();
    let base = render(&value).to_string().len();
    let mut used = base;
    for row in rows {
        // Account for count digit growth as well as commas and escaped text.
        let count = prefix.len() + 1;
        let next = used
            + response::outline_row_bytes(&row, mcp)
            + usize::from(!prefix.is_empty())
            + count.to_string().len()
            - prefix.len().max(1).to_string().len();
        if next > budget {
            break;
        }
        prefix.push(row);
        used = next;
    }
    // A compact response without selection identity must not return rows.
    if value.get("source").is_some() {
        value["reference_count"] = json!(prefix.len());
        value["references"] = Value::Array(prefix);
    }
    render(&value)
}
