## Decision evidence

- [x] Compare parser alternatives, separate grammar responsibilities from retrieval policy and define the worktree and citation gates in [design.md](design.md).
- [x] Add and run a repeatable baseline for a live process and a fresh process. See the [timing protocol](../../../benchmarks/retrieval-timing.md).
- [ ] Record fresh Codex discovery and a separate unprompted trial under the [roadmap](../../../specs/roadmap.md).
- [ ] Repeat on a pinned monorepo and compare rg with ignore. Record differential coverage, runtime cost and the packaging decision.
- [ ] Exercise coordinate invariants across generated sources and record whether proptest adds coverage.
- [ ] Compare Tree-sitter declarations to lexical blocks on held-out TS and TSX questions, including ambiguous and post-edit cases. Evaluate Oxc if the first parser misses a required case.
- [ ] Review each adoption decision against correctness, budget, latency and client outcomes. Revisit rmcp or Tantivy only if their triggering gaps are observed. Archive the change after recording decisions.
