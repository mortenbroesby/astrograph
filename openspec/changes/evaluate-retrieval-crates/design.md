## Goals

Deliver refactor evidence from the selected worktree within the caller's budget. Keep product evaluation on a pinned frontend monorepo distinct from engineering measurements of the scanner. The first timing fixture isolates basic local overhead. It cannot predict monorepo latency.

## Dependency decisions and alternatives

| Candidate | Decision and evidence needed |
| --- | --- |
| Criterion | Use only for development. Disable default features. Time an existing stdio process and a fresh process separately. Include the existing rg subprocess cost. Inspect the locked build on Rust 1.90. |
| ignore | Trial after the baseline. Compare against rg on nested and parent ignore files, ignored directories, escaping symlinks, hidden files, non-UTF-8 paths, unreadable files and linked worktrees. Record hit identity, coverage, cold startup, warm time, peak memory, binary size and removal of the external rg prerequisite. |
| proptest | Add as a development dependency when a generated case finds a gap in the existing deterministic coordinate tests. Preserve minimized counterexamples. |
| Tree-sitter + the TS/TSX grammar | First parser to trial. The grammars distinguish TS from TSX. Nodes expose byte ranges against the original buffer and incremental reparsing is available. Start with full-file parsing for selected candidates. Measure incremental reuse only when a cache exists. A separate C# grammar leaves a route to .NET. |
| Oxc | Strongest frontend-specific challenger. Its JS/TS/JSX/TSX parser produces a typed AST with spans. Its semantic layer is useful if lexical binding becomes the bottleneck. Require a compatible crate set on Rust 1.90 and measure equivalent answers before switching. |
| SWC | Viable typed ECMAScript/TypeScript AST with configurable syntax and TSX. Its compiler ecosystem is attractive if Astrograph later needs transformations. Compare span conversion against original UTF-8 before adoption. |
| Biome | Its error-tolerant, lossless JS/TS syntax tree is useful for partially edited buffers and trivia. Measure the dependency footprint of its parser and syntax packages if those cases defeat the first candidate. |
| rmcp / Tantivy | Trial the MCP SDK only for a reproduced protocol or discovery gap. Trial Tantivy if repeated scans dominate after file enumeration improves. Include index build, edit freshness and disk cost. |

Use an existing grammar. A homegrown declaration scanner would need to track comments, strings, nested scopes, JSX and incomplete edits. Keep Astrograph's own logic for query routing, repository-relative identity, ranking, citation verification, capped serialization and ambiguity. A syntax node establishes a declaration span. It does not prove a cross-package caller. Add narrowly scoped import/export and scope resolution with a negative same-name fixture before claiming an edge. Report malformed or unsupported files and retain the lexical path.

## Toolchain and dependency cost

Astrograph pins Rust 1.90. Criterion 0.8.2 declares Rust 1.86 and MIT/Apache-2.0 licensing. Cargo added 41 packages to the lockfile for the dev target with default features disabled. That still adds CI compile work. Keep full timing runs opt-in. The existing Python agent benchmarks remain the end-to-end oracle. The RustSec advisory database had no entry filed directly against Criterion at the time of inspection; this is not a transitive dependency audit.

Cargo on Rust 1.90 selected Oxc parser 0.110.0 while reporting 0.160.0 as latest. Treat version and toolchain drift as part of the tradeoff. SWC 48.1.0 reports no declared minimum Rust version in its package metadata. Neither alternative was compiled in this trial.

**Historical use-site binding trial.** The trial used Oxc semantic analysis for TS/TSX navigation from a supported call or JSX use to a named import. Match the reference and binding to the original source bytes. The trial parser supplied import, use, export and declaration spans. The importing file was parsed once, and the module resolver verified the destination. The current implementation uses registered Tree-sitter parsing and shared binding analysis. The [binding comparison](../../../benchmarks/declaration-trial/oxc-bindings.md) shows where scope resolution recovers an otherwise missed link and records the dependency cost.


## Experiment sequence

First establish that a fresh Codex session can call the current tool, then measure unprompted adoption separately. Compare scan methods on the same pinned source and hardware. For parser trials freeze a held-out picker-to-draft task with a duplicate symbol, a renamed import, a TSX callback, malformed code and a post-edit case. Compare lexical blocks with syntax spans under the same serialized budget. Record required evidence recovered, false links, missed evidence, fallback reads, tokens and latency. Retain or reject each candidate with the raw results. Keep semantic search, persistent indexes and parallel traversal conditional on a measured gap.

## Upstream references

- [PhotoCraft compose development dependencies and benchmark target](https://github.com/storytold/photocraft/blob/81fe7ba5962a8f3715974121a4e85ece26400214/crates/compose/Cargo.toml)
- [Criterion 0.8.2](https://docs.rs/criterion/0.8.2/criterion/) and [ignore walker](https://docs.rs/ignore/latest/ignore/struct.WalkBuilder.html)
- [Tree-sitter](https://tree-sitter.github.io/tree-sitter/), [TS and TSX grammars](https://github.com/tree-sitter/tree-sitter-typescript), [C# grammar](https://github.com/tree-sitter/tree-sitter-c-sharp)
- [Oxc parser](https://oxc.rs/docs/guide/usage/parser), [SWC parser](https://docs.rs/swc_ecma_parser/), [Biome parser](https://docs.rs/biome_js_parser/)
- [Official MCP Rust SDK](https://github.com/modelcontextprotocol/rust-sdk) and [Tantivy](https://docs.rs/tantivy/)

## Isolated grammar feasibility probe

On Intel macOS with Rust 1.90.0, a disposable binary compiled Tree-sitter 0.27.2 and tree-sitter-typescript 0.23.2. It parsed the two inputs below, each preceded by a comment containing a pear emoji and a CRLF. The TypeScript and TSX grammars each produced one error-free function declaration named `select`. Slicing the original UTF-8 string with the node's byte range recovered a declaration beginning with `function select(`. The grammar package compiles generated C during the build. Check supported release targets before shipping it.

```ts
export function select(x: string) { return x; }
```

```tsx
export function select() { return <button/>; }
```

This probe establishes build and byte-range feasibility. Import resolution, incomplete edits, relevance and client token savings still require the held-out trial.

## Implemented trial decisions

Ship the in-process ignore-aware walker and keep lexical search as the default. Four worker threads matched the pinned path set and improved median enumeration time in a paired traversal trial. Use Tree-sitter only when the caller explicitly requests a declaration. A definition may start in the middle of a source line, so generated tests now compare both ends of that range to an independent UTF-8 oracle. The additive MCP mode shares the existing response budget and emits partial coverage when syntax, verification, or the per-excerpt cap prevents a complete result.

For a concrete repository check we asked for `rankProducts` on the [pinned Nemlig checkout](https://github.com/mortenbroesby/everyday-assistants/tree/0780dc2d357f7c09751db156f3fdbbc922b42edb), with five hits and a 2,048-byte response budget. Declarations returned the exact function at `apps/nemlig-assistant/src/product-presentation.ts:135–141`. Lexical returned a surrounding block and two reference hits before budget truncation. All emitted byte slices matched disk. Four requests in a single process (lexical, declarations, declarations, lexical) took 0.613, 2.659, 1.643 and 0.306 seconds on a shared Intel Mac. These observations justify keeping the full parser scan opt-in. Before adding a cache, compare repeated queries on additional tasks and verify same-size edits and linked worktree isolation. Unprompted client adoption and semantic import resolution remain separate outcomes.
