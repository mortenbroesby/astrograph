mod call_hierarchy;
use call_hierarchy::verified_call_path::call_impact::change_impact;
mod changed_symbols;
mod committed_source;
mod compiler_implementations;
mod compiler_references;
mod control_source;
mod declarations;
mod direct_cli;
mod file_outline;
mod index;
mod local_import;
mod module_importers;
mod prepare_index;
mod repository_inventory;
mod response;
mod search;
mod selection;
mod semantic_references;
mod source_range;
mod walker;

mod mcp;

use std::{env, process::ExitCode};

fn main() -> ExitCode {
    let args: Vec<_> = env::args_os().skip(1).collect();
    let command = args.first().and_then(|arg| arg.to_str());
    let rest = args.get(1..).unwrap_or_default();
    match (command, rest) {
        (Some("--help" | "-h"), []) => {
            print!("{}", direct_cli::HELP);
            ExitCode::SUCCESS
        }
        (
            Some(
                cmd @ ("search"
                | "occurrences"
                | "follow-import"
                | "read-source"
                | "find-declaration"
                | "outline-file"
                | "outline-directory"
                | "find-references"
                | "find-implementations"
                | "find-module-importers"
                | "trace-call-path"
                | "compare-call-chain"
                | "changed-symbols"
                | "find-call-impact"
                | "compare-change-impact"
                | "direct-callees"
                | "prepare-index"
                | "reset-index"
                | "list-prepared"
                | "list-prepared-local-checkouts"),
            ),
            rest,
        ) => match direct_cli::run(
            match cmd {
                "list-prepared-local-checkouts" => "list-prepared",
                other => other,
            },
            rest,
        ) {
            Ok(()) => ExitCode::SUCCESS,
            Err(e) => {
                eprintln!("astrograph: {e}");
                ExitCode::from(2)
            }
        },
        (Some("--version"), []) => {
            println!("astrograph {}", env!("CARGO_PKG_VERSION"));
            ExitCode::SUCCESS
        }
        (Some("serve"), [flag, root]) if flag == "--root" => match mcp::serve(root.as_ref()) {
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
