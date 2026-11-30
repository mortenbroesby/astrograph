mod declarations;
mod direct_cli;
mod index;
mod local_import;
mod response;
mod search;
mod selection;
mod walker;

use serde_json::{Value, json};
use std::env;
use std::io::{self, BufRead, Write};
use std::path::Path;
use std::process::ExitCode;

fn handle(
    root: &Path,
    store: &mut selection::Store,
    warmup: &mut search::Warmup,
    msg: &Value,
) -> Option<Value> {
    let id = msg.get("id")?;
    let error = |code, message: &str| json!({"jsonrpc":"2.0","id":id,"error":{"code":code,"message":message}});
    let result = match msg["method"].as_str() {
        Some("initialize") => {
            let requested = msg["params"]["protocolVersion"].as_str();
            let version = requested
                .filter(|v| {
                    matches!(
                        *v,
                        "2024-11-05" | "2025-03-26" | "2025-06-18" | "2025-11-25"
                    )
                })
                .unwrap_or("2025-11-25");
            json!({"protocolVersion":version,"capabilities":{"tools":{}},"serverInfo":{"name":"astrograph","version":env!("CARGO_PKG_VERSION")}})
        }
        Some("ping") => json!({}),
        Some("tools/list") => {
            json!({"tools":[{"name":"search_code","annotations":{"readOnlyHint":true,"destructiveHint":false,"openWorldHint":false,"idempotentHint":false},"description":"Search source code in this checkout by keywords or identifiers. Returns ranked excerpts with relative paths, inclusive line numbers and half-open UTF-8 byte offsets.","inputSchema":{"type":"object","properties":{"query":{"type":"string","minLength":1,"maxLength":512},"path":{"type":"string","minLength":1,"maxLength":512,"description":"Checkout-relative source file required for occurrences mode."},"include":{"type":"string","minLength":1,"maxLength":512,"description":"Optional checkout-relative glob, such as **/*.py or **/Dockerfile. Selects eligible text sources for lexical search or narrows supported TypeScript declaration sources. Ignore rules still apply."},"mode":{"type":"string","enum":["lexical","declarations","selections","occurrences"],"default":"lexical","description":"Use declarations with an exact source name to find TS/TSX definitions, including named arrow bindings. Selections returns compact handles for later read_selected verification. Lexical searches by keywords; occurrences finds case-sensitive literal sites in one path."},"format":{"type":"string","enum":["json","compact","auto"],"default":"json"},"limit":{"type":"integer","minimum":1,"maximum":10,"default":5},"max_result_bytes":{"type":"integer","minimum":response::MIN_RESULT_BYTES,"maximum":u32::MAX,"description":"Maximum UTF-8 bytes in the serialized tool result."}},"required":["query"],"additionalProperties":false}},{"name":"follow_import","annotations":{"readOnlyHint":true,"destructiveHint":false,"openWorldHint":false,"idempotentHint":false},"description":"After finding an import in a TS/TSX file, follow its local name (the alias when present) to a directly exported declaration in a relative module. Returns exact source at both ends or an unresolved reason.","inputSchema":{"type":"object","properties":{"path":{"type":"string","minLength":1,"maxLength":512,"description":"Checkout-relative path of the importing file."},"name":{"type":"string","minLength":1,"maxLength":512,"description":"Name bound in the importing file."},"max_result_bytes":{"type":"integer","minimum":response::MIN_RESULT_BYTES,"maximum":u32::MAX}},"required":["path","name"],"additionalProperties":false}},{"name":"read_selected","annotations":{"readOnlyHint":true,"destructiveHint":false,"openWorldHint":false,"idempotentHint":true},"description":"Read a declaration selected in this session. Returns current source or stale after an edit.","inputSchema":{"type":"object","properties":{"handle":{"type":"string"}},"required":["handle"],"additionalProperties":false}}]})
        }
        Some("tools/call") if msg["params"]["name"] == "follow_import" => {
            let args = &msg["params"]["arguments"];
            let Some(path) = args["path"]
                .as_str()
                .filter(|s| !s.is_empty() && s.chars().count() <= 512)
            else {
                return Some(error(-32602, "expected import path"));
            };
            let Some(name) = args["name"]
                .as_str()
                .filter(|s| !s.is_empty() && s.chars().count() <= 512)
            else {
                return Some(error(-32602, "expected local import name"));
            };
            let budget = match args.get("max_result_bytes") {
                None => None,
                Some(v) => match v.as_u64().and_then(|n| u32::try_from(n).ok()) {
                    Some(n @ response::MIN_RESULT_BYTES..) => Some(n),
                    _ => return Some(error(-32602, "invalid max_result_bytes")),
                },
            };
            match local_import::follow(root, Path::new(path), name) {
                Ok(value) => response::import_result(value, budget),
                Err(e) => response::discovery_error(&e, budget),
            }
        }
        Some("tools/call") if msg["params"]["name"] == "read_selected" => {
            let Some(handle) = msg["params"]["arguments"]["handle"].as_str() else {
                return Some(error(-32602, "expected a selection handle"));
            };
            let value = match store.read(root, handle) {
                Ok(selection::Read::Stale) => json!({"status":"stale"}),
                Ok(selection::Read::Current(hit)) => json!({"status":"current","path":hit.path,
                    "start_line":hit.first,"end_line":hit.last,"start_byte":hit.bytes.start,
                    "end_byte":hit.bytes.end,"excerpt":hit.text}),
                Err(e) => {
                    return Some(
                        json!({"jsonrpc":"2.0","id":id,"result":response::discovery_error(&e,None)}),
                    );
                }
            };
            json!({"content":[{"type":"text","text":value.to_string()}]})
        }
        Some("tools/call") => {
            let args = &msg["params"]["arguments"];
            if msg["params"]["name"] != "search_code" {
                return Some(error(-32602, "Unknown tool"));
            }
            let Some(query) = args["query"]
                .as_str()
                .filter(|q| !q.trim().is_empty() && q.chars().count() <= 512)
            else {
                return Some(error(
                    -32602,
                    "Expected a nonempty query up to 512 characters",
                ));
            };
            let format = match args.get("format") {
                None => response::Format::Json,
                Some(value) if value == "json" => response::Format::Json,
                Some(value) if value == "compact" => response::Format::Compact,
                Some(value) if value == "auto" => response::Format::Auto,
                _ => return Some(error(-32602, "format must be json, compact or auto")),
            };
            let limit = match args.get("limit") {
                None => 5,
                Some(n) => match n.as_u64() {
                    Some(i @ 1..=10) => i as usize,
                    _ => return Some(error(-32602, "limit must be an integer from 1 to 10")),
                },
            };
            let max_result_bytes = match args.get("max_result_bytes") {
                None => None,
                Some(value) => match value.as_u64().and_then(|n| u32::try_from(n).ok()) {
                    Some(n @ response::MIN_RESULT_BYTES..) => Some(n),
                    _ => {
                        return Some(error(
                            -32602,
                            "max_result_bytes must be an integer from 320 to 4294967295",
                        ));
                    }
                },
            };
            let include = match args.get("include") {
                None => None,
                Some(value) => {
                    let Some(pattern) = value
                        .as_str()
                        .filter(|s| !s.is_empty() && s.chars().count() <= 512)
                    else {
                        return Some(error(
                            -32602,
                            "include must be a glob of 1 to 512 characters",
                        ));
                    };
                    match globset::GlobBuilder::new(pattern)
                        .literal_separator(true)
                        .build()
                    {
                        Ok(glob) => Some(glob.compile_matcher()),
                        Err(_) => return Some(error(-32602, "invalid include glob")),
                    }
                }
            };
            if args.get("path").is_some() && args["mode"] != "occurrences" {
                return Some(error(-32602, "path is only supported in occurrences mode"));
            }
            let result = match args.get("mode") {
                Some(mode) if mode == "occurrences" => {
                    let Some(path) = args
                        .get("path")
                        .and_then(Value::as_str)
                        .filter(|p| !p.is_empty() && p.chars().count() <= 512)
                    else {
                        return Some(error(
                            -32602,
                            "occurrences requires a checkout-relative path",
                        ));
                    };
                    if include.is_some() || query.contains(['\r', '\n']) {
                        return Some(error(
                            -32602,
                            "occurrences requires a single-line literal and no include glob",
                        ));
                    }
                    search::occurrences(root, query, Path::new(path), limit)
                }
                None => search::search(root, query, limit, include.as_ref(), warmup),
                Some(mode) if mode == "lexical" => {
                    search::search(root, query, limit, include.as_ref(), warmup)
                }
                Some(mode) if mode == "declarations" || mode == "selections" => {
                    declarations::search(
                        root,
                        query,
                        limit,
                        include.as_ref(),
                        mode == "selections",
                        warmup,
                    )
                }
                _ => {
                    return Some(error(
                        -32602,
                        "mode must be lexical, declarations, selections or occurrences",
                    ));
                }
            };
            match result {
                Ok(result) => response::search_result(result, max_result_bytes, store, format),
                Err(e) => response::discovery_error(&e, max_result_bytes),
            }
        }
        _ => return Some(error(-32601, "Unknown method")),
    };
    Some(json!({"jsonrpc":"2.0","id":id,"result":result}))
}

fn serve(root: &Path) -> io::Result<()> {
    if !root.is_absolute() || !root.is_dir() {
        return Err(io::Error::other("expected an absolute checkout directory"));
    }
    let root = root.canonicalize()?;
    let mut out = io::stdout().lock();
    let mut store = selection::Store::default();
    let mut warmup = search::Warmup::default();
    for line in io::stdin().lock().lines() {
        let response = match serde_json::from_str(&line?) {
            Ok(msg) => handle(&root, &mut store, &mut warmup, &msg),
            Err(_) => Some(
                json!({"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Parse error"}}),
            ),
        };
        if let Some(response) = response {
            writeln!(out, "{response}")?;
            out.flush()?;
            warmup.after_flush(&root);
        }
    }
    warmup.finish();
    Ok(())
}

fn main() -> ExitCode {
    let args: Vec<_> = env::args_os().skip(1).collect();
    let command = args.first().and_then(|arg| arg.to_str());
    let rest = args.get(1..).unwrap_or_default();
    match (command, rest) {
        (Some("--help" | "-h"), []) => {
            print!("{}", direct_cli::HELP);
            ExitCode::SUCCESS
        }
        (Some(cmd @ ("search" | "occurrences" | "follow-import")), rest) => {
            match direct_cli::run(cmd, rest) {
                Ok(()) => ExitCode::SUCCESS,
                Err(e) => {
                    eprintln!("astrograph: {e}");
                    ExitCode::from(2)
                }
            }
        }
        (Some("--version"), []) => {
            println!("astrograph {}", env!("CARGO_PKG_VERSION"));
            ExitCode::SUCCESS
        }
        (Some("serve"), [flag, root]) if flag == "--root" => match serve(root.as_ref()) {
            Ok(()) => ExitCode::SUCCESS,
            Err(e) => {
                eprintln!("astrograph: {e}");
                ExitCode::from(2)
            }
        },
        _ => {
            eprintln!("Usage: astrograph --version | astrograph serve --root ABS");
            ExitCode::from(2)
        }
    }
}
