## 1. Historical replay

- [x] 1.1 Inventory the two input formats and pin artifacts, labels, scorer and source identities. Define versioned attempt and report records.
- [x] 1.2 Implement one offline replay entrypoint for both artifacts using existing citation checks. Preserve every historical attempt and its provenance.
- [x] 1.3 Compute quality-adjusted costs with documented provider semantics, nulls and treatment of historical timing boundaries.
- [x] 1.4 Verify deterministic output twice, compare all native verdicts with the original scorer, and exercise wrong-source, malformed input, missing measurement and zero-success controls.
- [x] 1.5 Document commands and have an independent reviewer trace one pass and one failure on the exact candidate.

The independent controller verifier accepted candidate `19fad1f4` after the first verification required read-only negative controls. The reviewer traced a grounded citation and a wrong-range failure, checked Codex usage semantics and verified eight focused tests. GitHub merged the candidate at `66983bf0`. [Review and CI](https://github.com/mortenbroesby/astrograph/pull/248)
