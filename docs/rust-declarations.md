# Rust declarations

Current source builds link `tree-sitter-rust` **0.24.2** into the production
binary. Grammar loading is local and lazy; requests never fetch grammars or
load code from a checkout. Rust uses the shared provider, checked spans,
declaration cache and adapters used by [Zig](zig.md). The Rust adapter passes
the checked tree and an owned source buffer to ast-grep 0.51.4. It compiles
[embedded rules](../src/declarations/registered/rust.yml) once and matches
eligible nodes directly. This avoids reparsing and keeps lint suppression
comments from hiding symbols. The extra copy and matching cost buy broader
coverage. See [the comparison and replay](https://github.com/mortenbroesby/astrograph/issues/958).

| Operation | CLI | MCP |
| --- | --- | --- |
| File outline | `outline-file sample.rs` | `outline_file` |
| Directory outline | `outline-directory .` | `outline_directory` |
| Exact named-file lookup | `find-declaration sample.rs render` | `find_declaration` |
| Exact search | `search render --mode declarations` | `search_code`, mode `declarations` |
| Ranked name search | `search rend --mode symbols` | `search_code`, mode `symbols` |
| Selected source | Open reported lines with `read-source` | `search_code`, mode `selections`, then `read_selected` |
| Current line reads | `read-source sample.rs 1 4` | `read_source` |
| Prepare declaration cache | `prepare-index` | Subsequent MCP searches reuse prepared records |

Discovery covers file-level functions, structs and enums, trait method
signatures and default methods, inherent and trait implementation methods,
and named functions directly inside those function and method bodies.
A trait or implementation opens a scope without adding an outline row.
For example, searching for `mass` can return four declarations in file order
with parents `Weight`, `Weight for Tray`, `Tray` and `pack`. The last is a
function inside `pack`. Use the source position to distinguish repeated owners.

Simple generic types are supported. Inherent implementations keep their base
name (`Tray`), while a trait implementation retains the source text from the
trait through the self type (`Weight<T> for Tray<T>`).

Spans retain item visibility and modifiers. Leading documentation and attributes
are excluded. Names, half-open byte ranges, one-based inclusive lines and source
excerpts refer to original UTF-8 bytes, including CRLF. File extensions are
case-insensitive for declaration operations, preserving lexical routing.

Inline module contents, functions in expression blocks, qualified trait paths,
complex self types (including qualified paths, references and tuples), and
macro-generated items are excluded. Attributes are not evaluated, including
`cfg`; this is syntax discovery, not semantic Rust resolution. Imports,
references, callers, change comparison and compiler relationships retain their
existing language-specific scopes. Go remains unsupported for declarations.

Malformed Rust yields invalid or partial evidence, never complete absence.
Unsupported and unavailable files remain distinguishable from a supported empty
file. Shared visit, file, directory and response budgets still apply, with
explicit omissions of whole results. A selection identifies the entire source
snapshot: a same-size edit even outside the selected method makes the old handle
stale without an excerpt. Search again to retrieve current bytes. Cache identity
includes dialect, original source, shared engine, Rust rules and schema, and the
pinned grammar crate checksum (including generated parser and scanner).

## Reproducible evidence

The original fixture in `tests/test_rust_declarations.py` labels duplicate owners,
generic impls, Unicode and CRLF offsets, exclusions, preparation, same-size edits,
malformed source, unsupported extensions and bounded results through the actual
CLI and persistent MCP server. The first baseline run at
`5ec848e1bee73a205ab074765bd9ffbadf8130a5` failed
`RustDeclarations.test_outline_and_exact_bytes`: `unsupported` instead of
`resolved`. The same test exercises the repaired developer action.

A separate test retains lines 1–33 of `src/declarations/engine.rs` from that pinned MIT-licensed
Astrograph commit and independently labels `Symbol::checked` at lines 15–23.
It checks owner, exact byte range and source, then reopens the MCP selection.
The fixture runs in shallow checkouts without fetching history. The
existing native declaration evidence entry point runs both Zig and Rust fixtures
with its supplied native executable. Native hosted
results and frozen-contract acceptance belong to the controller and independent
verifier. No benchmark advantage, installed release or cross-target result is
claimed here.

Run from the repository root:

```sh
cargo build --locked --offline
python3 -B tests/test_rust_declarations.py -v
cargo test --locked declarations::registered
python3 -X utf8 rust/tests/worktrees.py target/debug/astrograph FileOutlineTests.test_frozen_shared_declaration_projections -v
python3 -B benchmarks/selected_stdio.py target/debug/astrograph
```

Also run the normal [Rust checks](development.md). The selected boundary from
[the verification guide](rust-verification.md) is stale selections; the live Rust
fixture and selected-source replay both exercise same-length edits.

## Grammar provenance and dependency decision

The pinned linked crate reuses the existing runtime and native build dependencies,
keeping parsing offline. No runtime grammar plugin, second Tree-sitter runtime or
parser generator is introduced. Its edition is 2021 with no declared MSRV; the
locked build uses Astrograph's Rust 1.90.0. ABI 15 is accepted by Tree-sitter
0.27.2. The crate includes a generated C parser and external C scanner, with no
local patches. Release-target qualification and dependency advisory enforcement
remain separate work.

- Supplier: [tree-sitter/tree-sitter-rust](https://github.com/tree-sitter/tree-sitter-rust), crate `tree-sitter-rust` 0.24.2.
- Crate VCS revision: `e2bee853694a1d3e0f6ef308fe3674542fec95d7`.
- Crate SHA-256: `439e577dbe07423ec2582ac62c7531120dbfccfa6e5f92406f93dd271a120e45` (Cargo.lock).
- Generated parser SHA-256: `9602518f9e57919910bf0e777e52f6bfc9325d4c182e998bdb4efd5682b76e4a`.
- Scanner SHA-256: `9609a2f92dbb7c32bc056fd8fb94e5478428f04496696aa08b048a9b66caf283`.
- Node schema SHA-256: `4b73a1248978340336100db455bf0731c23f9190568c9ae62265fa4a80a327d5`.
- Licence: MIT, Copyright (c) 2017 Maxim Sokolov. The crate's complete LICENSE is included in the repository LICENSE, alongside the pinned Zig upstream MIT notice omitted from its crate.

Rules and labels were written originally for Astrograph from the published node
schema. No other product's extraction implementation or rule tables were used.

## Historical checks for the original inherent-method implementation

Checks used Rust 1.90.0 in the assigned worktree at base
`5ec848e1bee73a205ab074765bd9ffbadf8130a5` with the uncommitted implementation.
The controller must repeat candidate gates on its committed head.

| Command | Observed result |
| --- | --- |
| `cargo build --locked --offline` | Passed; the new grammar is available offline. |
| `cargo fmt --all -- --check` | Passed. |
| `cargo clippy --locked --offline --all-targets -- -D warnings` | Passed. |
| `cargo test --locked --offline` | Passed: 62 unit, 10 cache and 8 CLI tests. |
| `python3 -B tests/test_rust_declarations.py -v` | Passed: 4 CLI/MCP journeys. |
| `python3 -B tests/test_zig_declarations.py -v` | Passed: 3 regression journeys. |
| `python3 -B rust/tests/stdio_contract.py target/debug/astrograph` | Matched all 31 frozen observations; bounded C# CLI/MCP checks passed. |
| `python3 -B benchmarks/selected_stdio.py target/debug/astrograph` | Passed in scan and persistent modes. |
| `python3 -X utf8 rust/tests/worktrees.py target/debug/astrograph -v` | Final run passed: 107 tests, one filesystem-dependent byte-filename skip. Includes both Zig and Rust native declaration fixture suites. |
| `cargo tree --locked --offline -i tree-sitter-language` | One shared 0.1.9 language interface; Rust reuses the 0.27.2 runtime. |

An additional `git archive` of the full pinned Astrograph commit was extracted
to a disposable checkout. CLI and MCP both reopened
`src/declarations/engine.rs::Symbol::checked`, with independently labelled lines
15–23, exact original bytes and a current MCP selection scoped to that path.
MCP schemas and non-description fields were compared against the base and were
unchanged. All 22 changed or new files were checked against the frozen write roots.

Observed improvement: the original unsupported Rust outline now returns seven
labelled declarations, including two same-name `render` methods owned by `First`
and `Second`. Exact and ranked discovery agree across scanned, cold and prepared
reads. Same-size edits invalidate both earlier handles without excerpts, and
fresh selection reads return the edited implementation.

Friction: `cargo generate-lockfile --offline` attempted a fresh resolution and
failed on the already-locked, yanked `pin-project-lite` 0.2.18. Running
`cargo build --offline` with the existing lockfile added only
`tree-sitter-rust` 0.24.2; subsequent checks used `--locked`. The first full
worktree run also exposed an expected expansion in its frozen layout snapshot:
`crates/worker/src/lib.rs::deliver` is now discoverable. Its new exact row is
labelled at bytes `0..19`; frozen layout, TypeScript and Python rows are preserved.
The focused corrected layout test passed. Indexed-search tools were unavailable,
so exploration used targeted native reads. Advisory tools (`cargo-audit` and
`cargo-deny`) were not installed; no current advisory scan is claimed.
