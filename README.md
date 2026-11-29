# Astrograph

Astrograph helps coding agents find and cite source in a local checkout. Its Rust server searches source text, locates TypeScript and TSX declarations, and checks whether a selected declaration is still current after an edit.

Start with the Codex walkthrough below. For product direction, read the [roadmap](specs/roadmap.md). For design decisions and measured results, see the [specification index](specs/README.md) and [benchmarks](benchmarks/README.md). The [original TypeScript implementation](https://github.com/mortenbroesby/astrograph/tree/2da8774) is available separately.

## Install with npm on macOS

Install the native CLI on Apple Silicon or Intel. It works with npm lifecycle
scripts disabled and requires no Rust compiler.

```sh
npm install --global astrograph@2.0.0
astrograph --version
```

Expect `astrograph 2.0.0`. From the checkout you want Codex to search, register
the installed executable and confirm which checkout it will use:

```sh
codex mcp add astrograph -- "$(command -v astrograph)" serve --root "$(pwd -P)"
codex mcp get astrograph
```

Start a new Codex session and ask it to use Astrograph to locate a TypeScript
declaration in that checkout and cite the file and line. To remove this
registration, run `codex mcp remove astrograph`.

The npm tarball contains one universal executable, its manifest, the package
README and the license. The [GitHub release](https://github.com/mortenbroesby/astrograph/releases/tag/v2.0.0)
also provides a standalone binary archive and checksums.

<details>
<summary>How the npm package is verified</summary>

[Staging run 46295640492](https://github.com/mortenbroesby/astrograph/actions/runs/46295640492)
packed the reviewed Apple Silicon and Intel executables with
`python3 -B packaging/npm/stage.py ARM64_BINARY INTEL_BINARY packed`.
Each native Mac ran `python3 -B rust/tests/npm_install.py packed/astrograph-2.0.0.tgz HOST`
with its own host (`arm64` or `x64`). Both installed identical bytes, exercised
stdio and tested upgrade and rollback against a synthetic 1.0.0 package.
The same command with `linux` verified npm rejected the package on Ubuntu.

</details>

## Install the pinned Rust build with Homebrew on macOS

With Homebrew installed, create a local tap and copy the formula into it. Use
the folder printed by Homebrew. The formula fetches the upstream source
archive, checks its SHA-256 and builds with the committed Cargo lockfile.
Homebrew supplies Rust as a build dependency.

```sh
brew tap-new --no-git local/astrograph-evaluation
formula_dir="$(brew --repository local/astrograph-evaluation)/Formula"
mkdir -p "$formula_dir"
recipe="https://api.github.com/repos/mortenbroesby/astrograph/git/blobs/5d4d066002db1a8c00e9fa6ceb09b68ded89a5c2"
curl -fLsS -H 'Accept: application/vnd.github.raw+json' "$recipe" -o "$formula_dir/astrograph.rb" &&
  echo "f458f96be32c56bce690b44944253b8337c95ef308633ed36dda4f57bd824166  $formula_dir/astrograph.rb" | shasum -a 256 -c - &&
  brew install --build-from-source local/astrograph-evaluation/astrograph
astrograph --version
```

Register the installed binary with the checkout you want to search:

```sh
codex mcp add astrograph -- "$(brew --prefix local/astrograph-evaluation/astrograph)/bin/astrograph" serve --root "/absolute/path/to/frontend app"
```

The same registration arguments work with `copilot mcp add`. To remove the
evaluation install, run `brew uninstall local/astrograph-evaluation/astrograph`
and `brew untap local/astrograph-evaluation`.

To roll the evaluation tap back from a later packaging revision to `0.1.0`,
first repeat the download and checksum check above for the pinned formula.
Once the checksum passes, remove the installed Astrograph kegs with
`HOMEBREW_NO_AUTOREMOVE=1 brew uninstall --force local/astrograph-evaluation/astrograph`, then run
`brew install --build-from-source local/astrograph-evaluation/astrograph`.
Confirm that `brew list --versions local/astrograph-evaluation/astrograph`
lists only `0.1.0` and run `brew test local/astrograph-evaluation/astrograph`.
The registered MCP command uses the formula prefix and resolves the restored
executable there.

The [formula](Formula/astrograph.rb) pins source revision
`bfa7ba78f66c4a3451226793af01acc57e2beea3`, which passed native stdio
verification in PR #244. The SHA-256 in the formula identifies the source archive.
The installation command above pins and verifies the formula file itself.

Run `python3 rust/tests/homebrew.py Formula/astrograph.rb` to reproduce the check
on an Apple Silicon host with Homebrew and an empty Astrograph Cellar entry.
The check verifies exact source retrieval after installation, after reinstalling
the same version, and after upgrading to a test-only Homebrew packaging revision.
It uninstalls Astrograph and checks removal of the executable. Hosted Apple
Silicon covered the installed lifecycle. Intel macOS 13.7.8 with Homebrew 7.0.6
verified formula resolution and archive fetch. Full Intel installation remains
unverified. The benchmark owner received the installed-binary evidence for the
separate client-cost trials. A public tap and release channel require a distribution
decision. [Installed-binary handoff](https://github.com/mortenbroesby/astrograph/issues/237#issuecomment-7253881094)

## Try refactor discovery locally

On macOS or Linux with rustup and a C compiler, build the locked
release from this checkout:

```sh
cargo build --locked --release
```

Register the absolute path to `target/release/astrograph` in your stdio MCP
client. Pass `serve`, `--root`, and the absolute checkout path as separate arguments.

On macOS with the Xcode Command Line Tools installed:

```sh
codex mcp add astrograph -- "$PWD/target/release/astrograph" serve --root "/absolute/path/to/frontend app"
```

Copilot CLI accepts the same command and arguments with `copilot mcp add`.
These commands register a fixed checkout in the client's user configuration.
If `CARGO_TARGET_DIR` is set, use the corresponding release path below that
directory instead.

On macOS or Linux with Codex CLI and Python 3, you can instead install the
release and the local launcher:

```sh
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

## Search and source verification

To connect another MCP client, configure it to run the absolute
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

For additional literal sites in a file already discovered, use
`search_code({"query":"focusKey","mode":"occurrences","path":"demos/canvas-tv/remote-pad.tsx","limit":10})`.
The query is case-sensitive and single-line; each matching line yields a site in
source order with up to six surrounding lines on either side. Multiple matches
on one line count as one site, and contexts may overlap. The path must be one
eligible checkout-relative source file; hidden, ignored, symlinked and unsupported
files are excluded. The normal 512 KiB file, 4096-byte excerpt, ten-row and
serialized result limits apply. Coverage is partial if a file cannot be read;
`occurrences_omitted` reports sites omitted by the row or excerpt limit. Budget truncation is reported
separately. This is literal evidence, not import or binding resolution.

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

For successful stdio searches, the first text item contains the JSON hit array by
default (also `format: "json"`). Request `format: "compact"` for a MUNCH/1
`gen1` table whose decoded object has a `hits` array; `format: "auto"` chooses
it only when the complete serialized tool result is at least 15% smaller than
JSON for the same rows. Clients can decode it with the [MUNCH specification](https://github.com/jgravelle/jcodemunch-mcp/blob/42935709115e8b74b0b5f33164360785912c79e4/SPEC_MUNCH.md).
The server falls back to JSON when the pinned decoder cannot preserve a value,
or when an empty compact result cannot fit the byte budget. The format may
therefore vary even for an explicit compact request; inspect the text header.
See the [stdio fixture and measurements](benchmarks/compact-search-results.md).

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

Run the core Rust and worktree checks from the repository root.

```sh
cargo fmt --all -- --check
cargo clippy --locked --all-targets -- -D warnings
cargo build --locked
cargo test --locked
python3 -X utf8 rust/tests/worktrees.py target/debug/astrograph -v
```

To replay the macOS release checks for source retrieval, build the shipped profile and run the same fixtures against that executable:

```sh
cargo build --locked --release
python3 rust/tests/native_stdio.py target/release/astrograph
python3 -X utf8 rust/tests/worktrees.py target/release/astrograph -v
python3 -X utf8 benchmarks/selected_stdio.py target/release/astrograph
```

In the worktree test output, compare the two `long-path` records across Apple Silicon, Intel macOS and Linux. For each checkout compare its source digest, byte offsets, coverage and serialized size against its budget. The `case volume` lines report the filesystem behavior actually observed. The byte-filename test reports a skip when the volume cannot create its fixture. The selected-source replay checks that edits invalidate earlier selections.

See [Contributing](CONTRIBUTING.md) for toolchain and review conventions, [Security](SECURITY.md) for reporting concerns, and [LICENSE](LICENSE) for Astrograph’s MIT license.

<a id="opt-in-to-local-indexing"></a>
## Automatic local indexing

Start the Astrograph MCP server with `serve --root ABSOLUTE_WORKTREE`. Codex and Copilot automatically share a lazy SQLite cache across sessions. Each process discovers its own live files and verifies excerpts before returning them. No target repository configuration file or indexing command is required once the client is connected.

| Platform | Default directory |
|---|---|
| macOS | `~/Library/Caches/astrograph` |
| Linux | `$XDG_CACHE_HOME/astrograph`, falling back to `~/.cache/astrograph` |

Astrograph creates the cache directory when it has delivered a result and has records to persist. Use an absolute `ASTROGRAPH_CACHE_DIR` to choose a different location outside the checkout. If storage is unavailable, searches use live source. On Unix, this fallback also applies when the default directory belongs to another user or grants access to group or other users. Set `ASTROGRAPH_NO_CACHE=1` in the server environment for scan-only operation, including when a cache directory is configured. Restart the client session to apply environment changes.

A cold declaration lookup parses live files to establish syntax coverage. The bounded worker can reuse spans already extracted for that answer and fills other missing records after delivery. Each server accepts up to 8 MiB or 4,096 files per batch. A normal shutdown waits for accepted work. Later sessions can use committed rows after interruption. Set `ASTROGRAPH_INDEX_STATS=1` for foreground parse, scan and reuse counts on stderr. To reset, close the clients and remove the database files in the dedicated cache directory.

[Codex-to-Copilot handoff measurements](benchmarks/local-index/client-journey/README.md)
