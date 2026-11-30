# Install Astrograph

## npm on macOS

Install the native CLI on Apple Silicon or Intel. It works with npm lifecycle
scripts disabled and requires no Rust compiler.

```sh
npm install --global astrograph@2.1.0
astrograph --version
```

Expect `astrograph 2.1.0`. From the checkout you want Codex to search, register
the installed executable and confirm which checkout it will use:

```sh
codex mcp add astrograph -- "$(command -v astrograph)" serve --root "$(pwd -P)"
codex mcp get astrograph
```

Start a new Codex session and ask it to use Astrograph to locate a TypeScript
declaration in that checkout and cite the file and line. To remove this
registration, run `codex mcp remove astrograph`.

The npm tarball contains one universal executable, its manifest, the package
README and the license. The [GitHub release](https://github.com/mortenbroesby/astrograph/releases/tag/v2.1.0)
also provides a standalone binary archive and checksums.

## Build from source and connect a client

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
