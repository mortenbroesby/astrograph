# Astrograph

Astrograph aims to help coding agents answer questions about a local checkout with a small amount of verifiable source. An agent should be able to start with a symptom, discover which code owns the behavior, follow it across files, and cite the lines that settle the question.

The [product goal and release scope](specs/roadmap.md#product-goal) define the intended users, outcomes and non-goals.

The Rust CLI provides `--version` and a local stdio search server, `serve --root`. The [first laptop journey and delivery plan](specs/roadmap.md) explains how a developer will connect the executable to Codex CLI, discover a refactoring opportunity across frontend app and shared code, and check the answer against the current working tree. The existing [benchmark pilot](benchmarks/README.md) records earlier Codex and Copilot observations.

[Specification index](specs/README.md) · [Original TypeScript implementation](https://github.com/mortenbroesby/astrograph/tree/2da8774)

Developers can start with [the engineering workflow](AGENTS.md) and its [design and evidence](engineering/DESIGN.md).

## Try refactor discovery locally

On macOS or Linux with Codex CLI, Python 3, rustup and a C compiler, install
the local Rust pilot and launcher from this checkout:

```sh
cargo build --locked --release
mkdir -p "$HOME/.local/bin"
install -m 755 target/release/astrograph "$HOME/.local/bin/astrograph-local"
install -m 755 bin/astrograph-codex "$HOME/.local/bin/astrograph-codex"
```

From the root of the repository or worktree you want to explore, run
`~/.local/bin/astrograph-codex .`. You can also pass an explicit checkout path,
including a plain directory, then any Codex options. Use the first path argument
to select the workspace. For example, `astrograph-codex . -m MODEL` selects an
available Codex model. The launcher sets the server executable, root and tool
allowlist for that process. It requires no target-repository files or global MCP
registration.

Try a known function name first: “Use Astrograph to find declarations named
`myFunction`, then read the selected declaration and cite the exact lines.”
For a broader question, try “Where is this behavior implemented? Use Astrograph
to find the relevant source.” Lexical lookup and TS/TSX declaration reads are
available today. Resolving import aliases or enumerating every caller still
requires checking the references separately.

Build with `cargo build --locked --release`. The build requires a C compiler for the bundled TypeScript grammars. The executable walks the checkout in-process.
Start a local stdio MCP server by configuring your client to run the absolute
path to `target/release/astrograph` with the arguments `serve --root` followed
by the absolute path of the worktree you want to search. No target repository
configuration or generated index is required. The experimental `search_code`
tool ranks small source excerpts and returns file paths, inclusive one-based line numbers and zero-based UTF-8 byte offsets. Slicing the file bytes from `start_byte` up to (excluding) `end_byte` reproduces the excerpt for that read.
The server recursively searches the supplied checkout at any directory depth. A
monorepo package, a linked worktree and a plain source directory all use the
same entry point. No application name, package manager or `src` layout is required.
Lexical search recognizes common frontend, .NET, Rust, Python, Go, JVM and other source extensions by default. For other text formats or a narrower search, pass a
checkout-relative glob such as `{"query":"audit","include":"**/*.rs"}` or
`{"query":"FROM","include":"**/Dockerfile"}`. Ignore rules, symlink exclusions,
UTF-8 validation and size limits apply to these requests too.

Use `search_code({"query":"selectPear","mode":"declarations"})` for a case-sensitive
TS/TSX declaration lookup. Results include duplicate names in source order within
each file, with paths sorted across files. Functions, methods, classes, types,
interfaces, enums and simple variable bindings (including arrow callbacks) are
supported. A declaration span starts at the captured syntax node. For a variable,
that starts at its name. An import alias or call site needs a lexical search.
Files with syntax errors and matching declarations over 4096 bytes
yield partial coverage. The same result budget applies in either mode.

To verify a declaration across edits, use `mode: "selections"` and pass its
opaque `handle` to `read_selected` in the same server session. Selection rows
contain paths and coordinates without excerpts. A current read returns the exact
source. A changed, missing, ignored, expired or foreign selection returns
`stale` with no excerpt. The server retains its last 32 generated selections.

See the [Nemlig trial](benchmarks/nemlig-refactor/README.md) for the question,
client configuration and scoring criteria.

For successful stdio searches, the first text item contains the JSON hit array.
Read `structuredContent.source_coverage` to distinguish `complete` from
`partial`. A partial result also includes a text notice. Coverage describes
observed reads of eligible files during this search. Ripgrep ignore rules,
hidden paths and unsupported extensions define the scope. Hit and excerpt
limits still apply to a complete scan.

Pass the optional integer `max_result_bytes` (320 through 4294967295) to cap
the compact UTF-8 JSON result, including metadata and escaped text. The
JSON-RPC envelope and newline are outside this count. When only a ranked
prefix fits, the result sets `structuredContent.budget_truncated` and includes
a text notice. Source coverage is reported independently.

## Rust development

Install rustup, then run `cargo run --locked -- --version` from the repository
root to build the CLI and print its version. Rustup reads the toolchain and
component versions from `rust-toolchain.toml`.

Run the same checks as CI with the following commands.

```sh
cargo fmt --all -- --check
cargo clippy --locked --all-targets -- -D warnings
cargo build --locked
cargo test --locked
python3 rust/tests/worktrees.py target/debug/astrograph
```

See [Contributing](CONTRIBUTING.md) for toolchain and review conventions, [Security](SECURITY.md) for reporting concerns, and [LICENSE](LICENSE) for Astrograph’s MIT license.

<a id="opt-in-to-local-indexing"></a>
### Automatic local indexing

Start the Astrograph MCP server with `serve --root ABSOLUTE_WORKTREE`. Codex and Copilot automatically share a lazy SQLite cache across sessions. Each process discovers its own live files and verifies excerpts before returning them. No target repository configuration file or indexing command is required once the client is connected.

| Platform | Default directory |
|---|---|
| macOS | `~/Library/Caches/astrograph` |
| Linux | `$XDG_CACHE_HOME/astrograph`, falling back to `~/.cache/astrograph` |
| Windows | `%LOCALAPPDATA%\astrograph` |

Astrograph creates the cache directory when it has delivered a result and has records to persist. Use an absolute `ASTROGRAPH_CACHE_DIR` to choose a different location outside the checkout. If storage is unavailable, searches use live source. On Unix, this fallback also applies when the default directory belongs to another user or grants access to group or other users. Set `ASTROGRAPH_NO_CACHE=1` in the server environment for scan-only operation, including when a cache directory is configured. Restart the client session to apply environment changes.

A cold declaration lookup parses live files to establish syntax coverage. The bounded worker can reuse spans already extracted for that answer and fills other missing records after delivery. Each server accepts up to 8 MiB or 4,096 files per batch. A normal shutdown waits for accepted work. Later sessions can use committed rows after interruption. Set `ASTROGRAPH_INDEX_STATS=1` for foreground parse, scan and reuse counts on stderr. To reset, close the clients and remove the database files in the dedicated cache directory.

[Codex-to-Copilot handoff measurements](benchmarks/local-index/client-journey/README.md)
