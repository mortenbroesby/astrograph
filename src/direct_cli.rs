use crate::{local_import, response, search};
use std::ffi::{OsStr, OsString};
use std::io::{self, Write};
use std::path::Path;

pub(super) const HELP: &str = "\
Usage: astrograph COMMAND [OPTIONS]

  search QUERY                  Search source for keywords or identifiers
  occurrences PATH SYMBOL       List case-sensitive literal matches in one file
  follow-import PATH NAME       Resolve a local TypeScript import by its bound name
  serve --root ABS              Start the MCP stdio server
  --version                     Print the version

Direct retrieval options:
  --root DIR                    Checkout to read (default: current directory)
  --limit N                     Maximum hits for search or occurrences (1–10, default 5)
  --max-result-bytes N          Cap JSON bytes before the final newline (minimum 320)
  --                            Treat remaining arguments as literal values
  --help, -h                    Show this help

Search and occurrences print JSON with hits and source_coverage. A resolved import
includes import and destination. An empty search or unresolved binding exits 0.
Invalid arguments and retrieval failures exit 2 with a diagnostic on stderr.
";

fn number(raw: &OsStr, option: &str) -> Result<u32, String> {
    raw.to_str()
        .and_then(|s| s.parse().ok())
        .ok_or_else(|| format!("{option} requires an unsigned integer"))
}

fn text<'a>(raw: &'a OsStr, label: &str) -> Result<&'a str, String> {
    raw.to_str()
        .filter(|s| !s.trim().is_empty() && s.chars().count() <= 512)
        .ok_or_else(|| format!("{label} requires 1–512 characters"))
}

pub(super) fn run(command: &str, args: &[OsString]) -> Result<(), String> {
    let mut root = Path::new(".");
    let mut positional = Vec::new();
    let mut limit = None;
    let mut budget = None;
    let mut args = args.iter().map(OsString::as_os_str);
    while let Some(arg) = args.next() {
        match arg.to_str() {
            Some("--help" | "-h") => {
                return io::stdout()
                    .lock()
                    .write_all(HELP.as_bytes())
                    .map_err(|e| e.to_string());
            }
            Some("--") => {
                positional.extend(args);
                break;
            }
            Some(option @ ("--root" | "--limit" | "--max-result-bytes")) => {
                let value = args
                    .next()
                    .ok_or_else(|| format!("missing value for {option}"))?;
                match option {
                    "--root" => root = Path::new(value),
                    "--limit" => {
                        let n = number(value, option)?;
                        if !(1..=10).contains(&n) {
                            return Err("--limit must be 1–10".into());
                        }
                        limit = Some(n as usize);
                    }
                    _ => {
                        let n = number(value, option)?;
                        if n < response::MIN_RESULT_BYTES {
                            return Err(format!(
                                "--max-result-bytes must be at least {}",
                                response::MIN_RESULT_BYTES
                            ));
                        }
                        budget = Some(n);
                    }
                }
            }
            Some(s) if s.starts_with('-') => {
                return Err(format!(
                    "unknown option {s}; use -- before a literal starting with '-'"
                ));
            }
            _ => positional.push(arg),
        }
    }
    let root = root
        .canonicalize()
        .map_err(|e| format!("opening checkout {}: {e}", root.display()))?;
    if !root.is_dir() {
        return Err(format!("checkout is not a directory: {}", root.display()));
    }
    let mut warmup = search::Warmup::default();
    let value = match (command, positional.as_slice()) {
        ("search", [query]) => {
            let hits = search::search(
                &root,
                text(query, "query")?,
                limit.unwrap_or(5),
                None,
                &mut warmup,
            )
            .map_err(|e| format!("search failed: {e}"))?;
            response::direct_search_result(hits, budget)
        }
        ("occurrences", [path, symbol]) => {
            let query = text(symbol, "symbol")?;
            if query.contains(['\r', '\n']) {
                return Err("occurrences requires a single-line literal".into());
            }
            let path = Path::new(
                path.to_str()
                    .ok_or("source path must be UTF-8 to include in JSON")?,
            );
            let hits = search::occurrences(&root, query, path, limit.unwrap_or(5))
                .map_err(|e| format!("reading {}: {e}", path.display()))?;
            response::direct_search_result(hits, budget)
        }
        ("follow-import", [path, name]) => {
            if limit.is_some() {
                return Err("--limit applies to search and occurrences".into());
            }
            let path = Path::new(
                path.to_str()
                    .ok_or("source path must be UTF-8 to include in JSON")?,
            );
            let value = local_import::follow(&root, path, text(name, "name")?)
                .map_err(|e| format!("following import in {}: {e}", path.display()))?;
            response::direct_import_result(value, budget)
        }
        _ => {
            return Err(format!(
                "invalid arguments for {command}; run astrograph {command} --help"
            ));
        }
    };
    {
        let mut stdout = io::stdout().lock();
        writeln!(stdout, "{value}")
            .and_then(|()| stdout.flush())
            .map_err(|e| e.to_string())?;
    }
    warmup.after_flush(&root);
    warmup.finish();
    Ok(())
}
