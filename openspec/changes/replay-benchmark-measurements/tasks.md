## 1. Historical replay

- [ ] 1.1 Inventory the two input formats and pin artifacts, labels, scorer and source identities. Define versioned attempt and report records.
- [ ] 1.2 Implement one offline replay entrypoint for both artifacts using existing citation checks. Preserve every historical attempt and its provenance.
- [ ] 1.3 Compute quality-adjusted costs with documented provider semantics, nulls and treatment of historical timing boundaries.
- [ ] 1.4 Verify deterministic output twice, compare all native verdicts with the original scorer, and exercise wrong-source, malformed input, missing measurement and zero-success controls.
- [ ] 1.5 Document commands and have an independent reviewer trace one pass and one failure on the exact candidate.
