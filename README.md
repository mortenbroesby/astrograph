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
npm install --global astrograph@2.1.0
astrograph --version
codex mcp add astrograph -- "$(command -v astrograph)" serve --root "$(pwd -P)"
```

The version command should print `astrograph 2.1.0`. Start a new Codex session
and try this with a function name from your checkout:

> Use Astrograph to find the declaration of `myFunction`. Read its source and
> cite the file and lines where it is defined.

### Use the CLI

Run these commands from your repository:

```sh
astrograph outline-file src/view.ts
astrograph find-references src/view.ts render
astrograph trace-call-path 'src/entry.ts::dispatch#function' 'src/pay.ts::charge#function'
astrograph find-call-impact 'src/pay.ts::charge#function'
astrograph read-source src/view.ts 4 12
astrograph search calculate
astrograph occurrences src/view.ts calculate
astrograph follow-import src/view.ts calculate
```

`find-call-impact TARGET` (MCP: `find_call_impact` with `repo` and `symbol_id`)
finds callers within two supported direct calls of one current function. Use
`--max-depth 1` for direct callers only. Each caller has one deterministic shortest
route with exact call sites and declarations. Unsupported relationships and
analysis or response limits report partial coverage. Returned routes stay whole.
This JS/TS operation is available in a current source build.

`trace-call-path SOURCE TARGET` (MCP: `trace_call_path`) follows a shortest
verified route between two current JS/TS function symbol IDs. Every hop includes
exact current call-site and declaration evidence to open with `read-source`.
The default maximum depth is four, configurable from one to eight. Cycles
terminate and equal-length routes are repeatable. Depth, analysis and response
limits return explicit incomplete evidence with no partial path. This covers
supported static direct calls, aliases and relative named imports; runtime and
dynamic dispatch remain outside scope. See [arguments and limits](docs/cli.md).
Available in a current source build.

`find-references PATH NAME` (MCP: `find_references` with `repo` and
`symbol_id: "relative/path::name#function"`) finds exact identifier uses of a
current named JS/TS function, including callbacks, values and direct relative
named imports. Each row includes a `site` and labels a `local` or `imported` use;
imported rows include the import statement that connects the binding. Open a
site with `read-source` or `read_source`. Lexical shadows, declaration names,
properties and uses of separate alias bindings are excluded. Results cover a
supported subset; skipped files, unresolved relative imports and truncation
make coverage partial. Reexports, package resolution and dynamic dispatch
remain unsupported. Available in a current source build.

`outline-file PATH` (MCP: `outline_file`) accepts a literal checkout-relative JS/TS
or Python path. Rows contain `name`, `kind`, `parent` (owning class for methods),
`path`, one-based inclusive `start_line`/`end_line` and half-open UTF-8
`start_byte`/`end_byte`. Use a row's lines with `read-source` (`read_source`) to open
current source. Outlines read fresh source on each call.

The supported subset is top-level named functions and classes, function-valued
JS/TS variable bindings, and direct named class methods (including constructors,
accessors and Python decorated methods). Nested declarations, class fields and
dynamic method keys are excluded. Export prefixes and Python decorators are
outside declaration byte spans. A range read returns complete lines and is
subject to the existing 4096-byte excerpt limit.

`--limit` defaults to 100 outline rows (1–1000); `--max-result-bytes` defaults to
16384 (minimum 320, with a hard cap of 65536). MCP uses `limit` and
`max_result_bytes`. Budgets include the serialized MCP envelope and retain only
whole rows in source order.
`entry_count` reports the supported declarations before limiting;
`entries_omitted`, `budget_truncated` and `source_coverage: "partial"` identify
omissions. `resolved` with zero entries is a supported empty outline;
`unavailable`, `unsupported` and `invalid` distinguish source access, language and
syntax failures. Complete coverage refers to the supported subset.

[CLI command reference](docs/cli.md)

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

[Browse all documentation](docs/README.md) · [Benchmarks and measured results](benchmarks/README.md) · [Roadmap](https://github.com/mortenbroesby/astrograph/blob/main/specs/roadmap.md) · [Specifications](specs/README.md) · [Original Node implementation](https://github.com/mortenbroesby/astrograph/tree/2da8774)

---

## ⚖️ License

MIT. See [LICENSE](./LICENSE).

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

## 🙏 Acknowledgements

- [Oxc](https://oxc.rs/) for TypeScript and TSX parsing and lexical binding analysis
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
