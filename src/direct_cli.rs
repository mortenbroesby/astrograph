use crate::{declarations, file_outline, local_import, response, search, source_range};
use clap::{Parser, Subcommand, error::ErrorKind, value_parser};
use std::ffi::{OsStr, OsString};
use std::io::{self, Write};
use std::path::{Path, PathBuf};

pub(super) const HELP: &str = "\
Usage: astrograph COMMAND [OPTIONS]

  search QUERY                  Search source for keywords or identifiers
  occurrences PATH SYMBOL       List case-sensitive literal matches in one file
  follow-import PATH NAME       Resolve a local TypeScript import by its bound name
  find-declaration PATH NAME    Find an exact declared name in a literal JS/TS, C#, Python, Zig or Rust path
  find-call-impact TARGET       Find upstream callers within two verified call hops
  compare-change-impact         Compare verified impact for all changed JS/TS functions
  direct-callees SYMBOL         Find verified direct callees of a selected function
  trace-call-path SOURCE TARGET Trace a verified JS/TS path between symbol IDs
  compare-call-chain PATH ENTRY Compare a verified same-file or direct import call chain with HEAD
  changed-symbols PATH          Compare named declarations with HEAD
  find-references PATH NAME     Find verified JS/TS uses or prepared C# references
  find-module-importers PATH    Find verified direct importers of a module or workspace export
  outline-file PATH             Outline JS/TS, C#, Python, Zig or Rust declarations and supported methods
  outline-directory PATH        Browse declarations or layout under a directory (root: .)
  read-source PATH FIRST LAST   Read exact source lines by inclusive range (optional --include GLOB)
  prepare-index                 Prepare current JavaScript, TypeScript, C#, Python, Zig and Rust declaration records
  reset-index                   Reset reusable records for one current prepared checkout
  list-prepared                 List explicitly prepared local checkout roots
  serve --root ABS              Start the MCP stdio server
  --version                     Print the version

Direct retrieval options:
  --root DIR                    Checkout to read (default: current directory)
  --mode lexical|declarations|symbols   Search mode (default lexical); symbols ranks partial declaration names
  --include GLOB                Checkout-relative search/read scope; ignore rules still apply
  --limit N                     Hits (1–10, default 5); outline entries (1–1000, default 100)
  --max-depth N                 Path hops (1–8, default 4); impact hops (1–2, default 2)
  --max-result-bytes N          Cap JSON bytes before the final newline (minimum 320)
  --                            Treat remaining arguments as literal values
  --help, -h                    Show this help

Search and occurrences print JSON with hits and source_coverage. A resolved import
includes import and destination. An empty search or unresolved binding exits 0.
Invalid arguments and retrieval failures exit 2 with a diagnostic on stderr.
";

fn text<'a>(raw: &'a OsStr, label: &str) -> Result<&'a str, String> {
    raw.to_str()
        .filter(|s| !s.trim().is_empty() && s.chars().count() <= 512)
        .ok_or_else(|| format!("{label} requires 1–512 characters"))
}

fn compile_include(pattern: Option<&OsStr>) -> Result<Option<globset::GlobMatcher>, String> {
    pattern
        .map(|pattern| {
            search::compile_include(text(pattern, "include")?)
                .map_err(|error| format!("invalid include glob: {error}"))
        })
        .transpose()
}

#[derive(Parser)]
#[command(name = "astrograph", no_binary_name = true, args_override_self = true)]
struct Options {
    #[arg(long, global = true, default_value = ".", allow_hyphen_values = true)]
    root: PathBuf,
    #[arg(long, global = true, value_parser = value_parser!(u32).range(1..=1000))]
    limit: Option<u32>,
    #[arg(long, global = true, value_parser = value_parser!(u32).range(i64::from(response::MIN_RESULT_BYTES)..))]
    max_result_bytes: Option<u32>,
    #[command(subcommand)]
    command: Retrieval,
}

#[derive(Subcommand)]
enum Retrieval {
    Search {
        query: OsString,
        #[arg(long, default_value = "lexical", value_parser = ["lexical", "declarations", "symbols"])]
        mode: String,
        #[arg(long)]
        include: Option<OsString>,
    },
    Occurrences {
        path: PathBuf,
        symbol: OsString,
    },
    FollowImport {
        path: PathBuf,
        name: OsString,
    },
    FindDeclaration {
        path: PathBuf,
        name: OsString,
    },
    FindCallImpact {
        target: String,
        /// Remove only the AST visit cap for this query. This can increase CPU time.
        #[arg(long)]
        unlimited_ast_visits: bool,
        #[arg(long, default_value_t = 2, value_parser = value_parser!(u32).range(1..=2))]
        max_depth: u32,
    },
    CompareChangeImpact {
        #[arg(long, default_value_t = 2, value_parser = value_parser!(u32).range(1..=2))]
        max_depth: u32,
    },
    DirectCallees {
        symbol: String,
    },
    TraceCallPath {
        source: String,
        target: String,
        #[arg(long, default_value_t = 4, value_parser = value_parser!(u32).range(1..=8))]
        max_depth: u32,
    },
    CompareCallChain {
        path: PathBuf,
        entry: String,
    },
    ChangedSymbols {
        path: PathBuf,
    },
    FindReferences {
        path: PathBuf,
        name: OsString,
        #[arg(long)]
        prepared: Option<PathBuf>,
    },
    FindModuleImporters {
        path: PathBuf,
    },
    OutlineFile {
        path: PathBuf,
    },
    OutlineDirectory {
        path: PathBuf,
        #[arg(long, default_value = "declarations", value_parser = ["declarations", "layout"])]
        view: String,
    },
    PrepareIndex,
    #[command(name = "reset-index")]
    ResetIndex,
    #[command(name = "list-prepared")]
    ListPrepared,
    ReadSource {
        path: PathBuf,
        first: usize,
        last: usize,
        #[arg(long)]
        include: Option<OsString>,
    },
}

pub(super) fn run(command: &str, args: &[OsString]) -> Result<(), String> {
    let Options {
        root,
        limit,
        max_result_bytes: budget,
        command,
    } = match Options::try_parse_from(
        std::iter::once(OsStr::new(command)).chain(args.iter().map(OsString::as_os_str)),
    ) {
        Ok(options) => options,
        Err(error) if error.kind() == ErrorKind::DisplayHelp => {
            return io::stdout()
                .lock()
                .write_all(HELP.as_bytes())
                .map_err(|error| error.to_string());
        }
        Err(error) => return Err(error.to_string()),
    };
    if !matches!(
        command,
        Retrieval::OutlineFile { .. } | Retrieval::OutlineDirectory { .. }
    ) && limit.is_some_and(|n| n > 10)
    {
        return Err("invalid value for --limit: must be 1–10 for search or occurrences".into());
    }
    let limit = limit.map(|value| value as usize);
    let inventory_only = matches!(command, Retrieval::ListPrepared);
    let root = if inventory_only || matches!(command, Retrieval::ResetIndex) {
        // Inventory discovery is deliberately independent of the selected
        // checkout. This also lets a caller report a registered root after it
        // has been removed or replaced.
        root
    } else {
        let root = root
            .canonicalize()
            .map_err(|e| format!("opening checkout {}: {e}", root.display()))?;
        if !root.is_dir() {
            return Err(format!("checkout is not a directory: {}", root.display()));
        }
        root
    };
    let mut warmup = search::Warmup::default();
    if !matches!(
        command,
        Retrieval::ListPrepared | Retrieval::ResetIndex | Retrieval::PrepareIndex
    ) {
        warmup.automatic = crate::prepare_index::Automatic::capture(&root);
    }
    let value = match command {
        Retrieval::PrepareIndex => {
            if limit.is_some() || budget.is_some() {
                return Err("--limit and --max-result-bytes do not apply to prepare-index".into());
            }
            crate::prepare_index::run(&root)?
        }
        Retrieval::ResetIndex => {
            if limit.is_some() || budget.is_some() {
                return Err("--limit and --max-result-bytes do not apply to reset-index".into());
            }
            crate::repository_inventory::reset(&root)
        }
        Retrieval::ListPrepared => {
            if limit.is_some() {
                return Err("--limit does not apply to list-prepared".into());
            }
            crate::repository_inventory::list(budget)
        }
        Retrieval::Search {
            query,
            mode,
            include,
        } => {
            let include = compile_include(include.as_deref())?;
            let query = text(&query, "query")?;
            let hits = if mode == "declarations" || mode == "symbols" {
                declarations::search(
                    &root,
                    query,
                    limit.unwrap_or(5),
                    include.as_ref(),
                    if mode == "symbols" {
                        declarations::SearchMode::Ranked
                    } else {
                        declarations::SearchMode::Exact
                    },
                    &mut warmup,
                )
            } else {
                search::search(
                    &root,
                    query,
                    limit.unwrap_or(5),
                    include.as_ref(),
                    &mut warmup,
                )
            }
            .map_err(|e| format!("search failed: {e}"))?;
            let retry = response::filtered_complete_miss(&hits, include.is_some());
            let mut result = response::direct_search_result(hits, budget);
            if retry {
                let mut args = serde_json::json!({"query":query, "mode":mode});
                if let Some(limit) = limit {
                    args["limit"] = limit.into();
                }
                if let Some(bytes) = budget {
                    args["max_result_bytes"] = bytes.into();
                }
                result["continuations"] = serde_json::json!([crate::control_source::retry(&args)]);
                if !response::fits(&result, budget)
                    && let Some(fields) = result.as_object_mut()
                {
                    fields.remove("continuations");
                }
            }
            result
        }
        Retrieval::Occurrences { path, symbol } => {
            let query = text(&symbol, "symbol")?;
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
        Retrieval::FindDeclaration { path, name } => {
            if limit.is_some() {
                return Err("--limit applies to search and occurrences".into());
            }
            text(path.as_os_str(), "source path")?;
            let result = declarations::lookup(&root, &path, text(&name, "name")?);
            response::declaration_result(result, budget, false)
        }
        Retrieval::FindCallImpact {
            target,
            max_depth,
            unlimited_ast_visits,
        } => {
            if limit.is_some() {
                return Err("--limit does not apply to call impact".into());
            }
            let mut args = serde_json::json!({"repo":root.to_str(), "symbol_id":target, "max_depth":max_depth, "unlimited_ast_visits":unlimited_ast_visits});
            if let Some(budget) = budget {
                args["max_result_bytes"] = budget.into();
            }
            crate::call_hierarchy::verified_call_path::call_impact::lookup(&root, &args, false)?
        }
        Retrieval::CompareChangeImpact { max_depth } => {
            if limit.is_some() {
                return Err("--limit does not apply to change impact".into());
            }
            let mut args = serde_json::json!({"repo":root.to_string_lossy(),"max_depth":max_depth});
            if let Some(budget) = budget {
                args["max_result_bytes"] = budget.into();
            }
            crate::change_impact::lookup(&root, &args, false)?
        }
        Retrieval::DirectCallees { symbol } => {
            if limit.is_some() {
                return Err("--limit does not apply to direct callees".into());
            }
            let args = serde_json::json!({
                "repo": root.to_str(),
                "symbol_id": symbol,
                "direction": "callees",
                "depth": 1,
            });
            let mut result = crate::call_hierarchy::lookup(&root, &args)?;
            if budget.is_some_and(|bytes| result.to_string().len() > bytes as usize) {
                crate::call_hierarchy::omit_callee_selections(&mut result);
            }
            response::direct_evidence_result(result, budget)
        }
        Retrieval::TraceCallPath {
            source,
            target,
            max_depth,
        } => {
            if limit.is_some() {
                return Err("--limit does not apply to call paths".into());
            }
            let mut args = serde_json::json!({"repo":root.to_str(), "source_symbol_id":source, "target_symbol_id":target, "max_depth":max_depth});
            if let Some(budget) = budget {
                args["max_result_bytes"] = budget.into();
            }
            crate::call_hierarchy::verified_call_path::lookup(&root, &args, false)?
        }
        Retrieval::CompareCallChain { path, entry } => {
            if limit.is_some() {
                return Err("--limit does not apply to call-chain comparison".into());
            }
            let mut args =
                serde_json::json!({"repo": root.to_str(), "path": path.to_str(), "entry": entry});
            if let Some(budget) = budget {
                args["max_result_bytes"] = budget.into();
            }
            crate::call_hierarchy::changes::lookup(&root, &args, false)?
        }
        Retrieval::ChangedSymbols { path } => {
            if limit.is_some() {
                return Err("--limit does not apply to changed symbols".into());
            }
            let mut args = serde_json::json!({"repo": root.to_str(), "path": path.to_str()});
            if let Some(budget) = budget {
                args["max_result_bytes"] = budget.into();
            }
            crate::changed_symbols::lookup(&root, &args, false)?
        }
        Retrieval::FindReferences {
            path,
            name,
            prepared,
        } => {
            if limit.is_some() {
                return Err("--limit does not apply to references".into());
            }
            let path = path.to_str().ok_or("source path must be UTF-8")?;
            let name = text(&name, "name")?;
            let mut args = serde_json::json!({"repo": root.to_str(), "symbol_id": format!("{path}::{name}#function")});
            if let Some(prepared) = prepared {
                args["prepared"] =
                    serde_json::json!(prepared.to_str().ok_or("preparation path must be UTF-8")?);
            }
            if let Some(budget) = budget {
                args["max_result_bytes"] = budget.into();
            }
            crate::semantic_references::lookup(&root, &args, false)?
        }
        Retrieval::FindModuleImporters { path } => {
            if limit.is_some() {
                return Err("--limit does not apply to module importers".into());
            }
            let path = path.to_str().ok_or("module path must be UTF-8")?;
            let mut args = serde_json::json!({"path": path});
            if let Some(budget) = budget {
                args["max_result_bytes"] = budget.into();
            }
            crate::module_importers::lookup(&root, &args, false)?
        }
        Retrieval::OutlineFile { ref path } | Retrieval::OutlineDirectory { ref path, .. } => {
            text(path.as_os_str(), "source path")?;
            let result = match command {
                Retrieval::OutlineDirectory { ref view, .. } => file_outline::outline_directory(
                    &root,
                    path,
                    limit.unwrap_or(file_outline::DEFAULT_LIMIT),
                    budget,
                    false,
                    if view == "layout" {
                        file_outline::DirectoryView::Layout
                    } else {
                        file_outline::DirectoryView::Declarations
                    },
                ),
                Retrieval::OutlineFile { .. } => file_outline::outline(
                    &root,
                    path,
                    limit.unwrap_or(file_outline::DEFAULT_LIMIT),
                    budget,
                    false,
                ),
                _ => unreachable!("outline match arm already narrowed"),
            };
            response::outline_result(result, budget, false)
        }
        Retrieval::ReadSource {
            path,
            first,
            last,
            include,
        } => {
            if limit.is_some() {
                return Err("--limit applies to search and occurrences".into());
            }
            text(path.as_os_str(), "source path")?;
            let include = compile_include(include.as_deref())?;
            let value = source_range::read(&root, &path, first, last, include.as_ref(), |value| {
                response::fits(value, budget)
            });
            response::direct_evidence_result(value, budget)
        }
        Retrieval::FollowImport { path, name } => {
            if limit.is_some() {
                return Err("--limit applies to search and occurrences".into());
            }
            let path = Path::new(
                path.to_str()
                    .ok_or("source path must be UTF-8 to include in JSON")?,
            );
            let value = local_import::follow(&root, path, text(&name, "name")?)
                .map_err(|e| format!("following import in {}: {e}", path.display()))?;
            response::direct_evidence_result(value, budget)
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
