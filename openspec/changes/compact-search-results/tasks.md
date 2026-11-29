## 1. Implement and verify

- [x] 1.1 Capture existing stdio JSON responses and write a failing compact-request trial. Include small and repeated results in lexical, declaration and selection modes.
- [x] 1.2 Add format negotiation and deterministic gen1 encoding at response assembly. Validate the complete serialized result at the minimum budget and either side of a truncation boundary.
- [x] 1.3 Decode actual stdio results with the pinned reference implementation. Compare every field and test Unicode, embedded quotes, blank lines, stale handles, partial coverage, empty results and invalid formats.
- [ ] 1.4 Publish JSON and MUNCH bytes and tokenizer counts for identical rows, including regressions, tokenizer identity and command. Evaluate whole-session cost separately in the behavior-tracing trials.

The controller replayed a compact price lookup on the release build of base 5d697b79. It returned one JSON row and failed the MUNCH header assertion. The same criterion passes on the candidate. The paired JSON controls and decoded compact trials are recorded in [the stdio fixture](../../../benchmarks/compact-search-results.md).

Wire and token measurements are recorded; whole-session cost remains for the
separate behavior-tracing trials.
