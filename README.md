<p align="center">
  <img src="docs/assets/astrograph-logo.svg" alt="Astrograph — local code intelligence for agents" width="520">
</p>

<p align="center">
  Give your coding agent a file, a line number, and the source behind its answer.
</p>

<p align="center">
  <a href="https://www.npmjs.com/package/astrograph"><img alt="npm version" src="https://img.shields.io/npm/v/astrograph?color=0f172a&label=npm"></a>
  <a href="https://github.com/mortenbroesby/astrograph/releases"><img alt="Native macOS release" src="https://img.shields.io/badge/macOS-Apple%20Silicon%20%26%20Intel-6366f1"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-14b8a6"></a>
</p>

<p align="center">
  <a href="#start-here">Start here</a> · <a href="#key-features">What you get</a> · <a href="#documentation">Documentation</a>
</p>

---

Astrograph provides a native CLI and local MCP server for exploring a checkout. A coding agent can
search for a piece of behavior, open the TypeScript declaration it found, and
check that the source still matches after an edit.

<a id="start-here"></a>
<a id="install-with-npm-on-macos"></a>
## 🚀 Start here

On an Apple Silicon or Intel Mac, install the native CLI with npm. From the
repository you want Codex to explore, run:

```sh
npm install --global astrograph@2.0.0
astrograph --version
codex mcp add astrograph -- "$(command -v astrograph)" serve --root "$(pwd -P)"
```

The version command should print `astrograph 2.0.0`. Start a new Codex session
and try this with a function name from your checkout:

> Use Astrograph to find the declaration of `myFunction`. Read its source and
> cite the file and lines where it is defined.

### Direct retrieval from a shell

Build the native CLI from this revision. From the Astrograph repository, run:

```sh
cargo build --release --locked
ASTROGRAPH="$(pwd)/target/release/astrograph"
"$ASTROGRAPH" --help
```

In the checkout you want to explore, run:

```sh
"$ASTROGRAPH" search calculate --limit 3
"$ASTROGRAPH" occurrences src/view.ts calculate
"$ASTROGRAPH" follow-import src/view.ts calculate
```

Add `--root DIR` to any command to select a different checkout. Each invocation
prints one JSON object. Search and occurrences return `hits` and `source_coverage`.
Hits include the path, excerpt, inclusive lines and half-open UTF-8 byte range.
A resolved import includes both `import` and `destination`. An unresolved import
includes a reason. Empty and unresolved results exit successfully.

Use `--max-result-bytes N` (minimum 320) to bound the serialized JSON before the
final newline. Check `budget_truncated` for omitted evidence. Errors exit with
status 2 and a diagnostic on stderr. Use `--` before a literal starting with a dash.

<a id="key-features"></a>
## ✨ What you get

- **Find the implementation.** Search source text across a checkout, narrow it with a glob, or list literal occurrences in one file.
- **Read the right declaration.** Look up TypeScript and TSX declarations by name and use their paths to distinguish duplicate matches.
- **Check a citation after an edit.** Reopen a selection in the same session. Astrograph returns the current source or marks the selection stale.
- **Bound the response.** Set a byte budget and see whether the search covered every eligible file or omitted results.

<a id="documentation"></a>
## 📚 Documentation

| I want to… | Guide |
| --- | --- |
| <a id="try-refactor-discovery-locally"></a>Connect another client, build on Linux, or launch Codex per worktree | [Installation and client setup](docs/installation.md) |
| <a id="search-and-source-verification"></a>Search by name, read exact source, or interpret partial results | [Retrieval guide](docs/retrieval.md) |
| <a id="automatic-local-indexing"></a><a id="opt-in-to-local-indexing"></a>Locate, disable, or reset the local cache | [Local indexing](docs/local-index.md) |
| <a id="rust-development"></a>Build, test, or verify a release | [Rust development](docs/development.md) |
| <a id="install-the-pinned-rust-build-with-homebrew-on-macos"></a>Reproduce the historical Homebrew install | [Pinned Homebrew build](docs/homebrew.md) |

[Browse all documentation](docs/README.md) · [Benchmarks and measured results](benchmarks/README.md) · [Roadmap](specs/roadmap.md) · [Specifications](specs/README.md) · [Original Node implementation](https://github.com/mortenbroesby/astrograph/tree/2da8774)

---

## ⚖️ License

MIT. See [LICENSE](./LICENSE).

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## 🙏 Acknowledgements

- [Tree-sitter](https://tree-sitter.github.io/tree-sitter/) and its grammar maintainers for local, structured parsing
- the [Model Context Protocol](https://modelcontextprotocol.io/) ecosystem for a common agent integration surface
- the open-source maintainers whose work makes local-first developer tooling possible

---

## 👤 Author

**Morten Broesby-Olsen** (mortenbroesby)

- GitHub: [@mortenbroesby](https://github.com/mortenbroesby)
- LinkedIn: [mortenbroesby](https://www.linkedin.com/in/morten-broesby-olsen/)

---

<p align="center">
  Made with ☕ and ⚡️ by Morten Broesby-Olsen
</p>
