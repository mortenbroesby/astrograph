## 1. Implement and verify

- [ ] 1.1 Capture existing stdio JSON responses and write a failing compact-request trial. Include small and repeated results in lexical, declaration and selection modes.
- [ ] 1.2 Add format negotiation and deterministic gen1 encoding at response assembly. Validate the complete serialized result at the minimum budget and either side of a truncation boundary.
- [ ] 1.3 Decode actual stdio results with the pinned reference implementation. Compare every field and test Unicode, embedded quotes, blank lines, stale handles, partial coverage, empty results and invalid formats.
- [ ] 1.4 Publish JSON and MUNCH bytes and tokenizer counts for identical rows, including regressions, tokenizer identity and command. Evaluate whole-session cost separately in the behavior-tracing trials.
