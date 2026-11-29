## Decision evidence

- [x] Compare parser alternatives, separate grammar responsibilities from retrieval policy and define the worktree and citation gates in [design.md](design.md).
- [x] Add and run a repeatable baseline for a live process and a fresh process. See the [timing protocol](../../../benchmarks/retrieval-timing.md).
- [x] Record fresh Codex discovery and a separate unprompted trial under the [roadmap](../../../specs/roadmap.md). [Client trials](../../../benchmarks/nemlig-refactor/codex-discovery.md).
- [x] Repeat on a pinned monorepo and compare rg with ignore. Record differential coverage, runtime cost and the packaging decision. [Walker trials](../../../benchmarks/walker-trial.md).
- [x] Exercise coordinate invariants across generated sources and record whether proptest adds coverage. The [generated declaration test](../../../src/declarations.rs) checks exact mid-line binding spans across names, Unicode prefixes, newline styles and edits across generated cases.
- [x] Compare Tree-sitter declarations to lexical blocks on held-out TS and TSX questions, including ambiguous and post-edit cases. Evaluate Oxc if the first parser misses a required case. [Frozen comparison](../../../benchmarks/declaration-trial/README.md).
- [ ] Repeat the unprompted refactor workload on held-out monorepo tasks at matched answer quality before claiming client savings. Review each adoption decision against correctness, budget, latency and client outcomes. Revisit rmcp or Tantivy only if their triggering gaps are observed. Archive the change after recording decisions.
