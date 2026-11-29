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

### Opt in to local indexing

Scanning remains the default. The [Codex-to-Copilot trial](benchmarks/local-index/client-journey/README.md) verifies reuse across an edit. Enable persistence for a repository when you want to trial repeat queries across client sessions.

On macOS, create the directory once:

```sh
mkdir -p -m 700 "$HOME/Library/Caches/astrograph"
```

In each client's repository-scoped MCP configuration, use the release executable with arguments `serve --root ABSOLUTE_WORKTREE`. Set the server environment variable `ASTROGRAPH_CACHE_DIR` to the absolute path of the directory you created. Use the expanded path in JSON or TOML. Each client can point to the same cache while serving its own worktree. On other platforms, use an existing private directory outside the checkout. This setup requires no tracked project files.

The server returns live results first and schedules bounded background indexing after response delivery. A cold declaration lookup still parses the current sources to answer the request. A single worker per server retains up to 8 MiB or 4,096 files in a batch. Later queries use committed records and scan any misses. Normal shutdown waits for the accepted batch. A terminated process can leave a partially populated cache.

Set `ASTROGRAPH_INDEX_STATS=1` to inspect foreground parse, scan and reuse counts on stderr. To return to scan mode, remove `ASTROGRAPH_CACHE_DIR` from the server environment and start a new session. To reset, close the clients and remove the disposable database files from that dedicated directory.
