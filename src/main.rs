mod search;

use serde_json::{Value, json};
use std::env;
use std::io::{self, BufRead, Write};
use std::path::Path;
use std::process::ExitCode;

fn handle(root: &Path, msg: &Value) -> Option<Value> {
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
            json!({"tools":[{"name":"search_code","description":"Search source code in this checkout by keywords or identifiers. Returns ranked excerpts with relative paths, inclusive line numbers and half-open UTF-8 byte offsets.","inputSchema":{"type":"object","properties":{"query":{"type":"string","minLength":1,"maxLength":512},"limit":{"type":"integer","minimum":1,"maximum":10,"default":5}},"required":["query"],"additionalProperties":false}}]})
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
            let limit = match args.get("limit") {
                None => 5,
                Some(n) => match n.as_u64() {
                    Some(i @ 1..=10) => i as usize,
                    _ => return Some(error(-32602, "limit must be an integer from 1 to 10")),
                },
            };
            match search::search(root, query, limit) {
                Ok(result) => {
                    let rows: Vec<_> = result.hits.into_iter().map(|h|json!({"path":h.path,"start_line":h.first,"end_line":h.last,"start_byte":h.bytes.start,"end_byte":h.bytes.end,"excerpt":h.text})).collect();
                    let mut content =
                        vec![json!({"type":"text","text":Value::Array(rows).to_string()})];
                    let coverage = if result.partial {
                        content.push(json!({"type":"text","text":"Source coverage is partial: some sources could not be searched or verified."}));
                        "partial"
                    } else {
                        "complete"
                    };
                    json!({"content":content,"structuredContent":{"source_coverage":coverage}})
                }
                Err(e) => {
                    json!({"isError":true,"content":[{"type":"text","text":format!("Source discovery failed: {e}")}]})
                }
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
    for line in io::stdin().lock().lines() {
        let response = match serde_json::from_str(&line?) {
            Ok(msg) => handle(&root, &msg),
            Err(_) => Some(
                json!({"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"Parse error"}}),
            ),
        };
        if let Some(response) = response {
            writeln!(out, "{response}")?;
            out.flush()?;
        }
    }
    Ok(())
}

fn main() -> ExitCode {
    let args: Vec<_> = env::args_os().skip(1).collect();
    match args.as_slice() {
        [arg] if arg == "--version" => {
            println!("astrograph {}", env!("CARGO_PKG_VERSION"));
            ExitCode::SUCCESS
        }
        [cmd, flag, root] if cmd == "serve" && flag == "--root" => match serve(root.as_ref()) {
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
