# Astrograph

Astrograph helps coding agents find and cite source in a local checkout. Its MCP
server searches text, locates TypeScript and TSX declarations, and checks whether
a selected declaration still matches the source after an edit.

## Install on macOS

```sh
npm install --global astrograph@2.0.0
astrograph --version
```

The expected output is `astrograph 2.0.0`. The package includes one universal
executable for Apple Silicon and Intel Macs. Installation works with npm
lifecycle scripts disabled and requires no Rust compiler.

## Use with Codex CLI

From the checkout you want Codex to search, register Astrograph as a local
stdio MCP server. The registration uses the checkout’s absolute path.

```sh
codex mcp add astrograph -- "$(command -v astrograph)" serve --root "$(pwd -P)"
codex mcp get astrograph
```

Start a new Codex session and ask it to use Astrograph to locate a TypeScript
declaration in that checkout and cite the file and line. To remove the
registration, run `codex mcp remove astrograph`.

## Package contents

The npm archive contains `bin/astrograph`, `package.json`, `README.md` and
`LICENSE`. The matching GitHub release provides the standalone Mac executable
in a tar archive, the npm tarball and their SHA-256 checksums.

[GitHub releases](https://github.com/mortenbroesby/astrograph/releases) · [Source build and other setup options](https://github.com/mortenbroesby/astrograph/blob/main/docs/installation.md#build-from-source-and-connect-a-client)
