## 1. Attribute actual Astrograph journeys offline

- [x] 1.1 Add opt-in attribution with validated private references, order-independent parent association and explicit uncertainty.
- [x] 1.2 Exercise direct/cell, shared, missing, unsupported, repeated and unsafe-reference fixtures; verify original default output.
- [x] 1.3 Reproduce all eight frozen #284 call records and digests, disjoint delivery groups, portable totals and out-of-order starts.
- [x] 1.4 Independently verify live retained receipts offline, publish scoped findings to #225 and record any unresolved coverage.


The read-only [eight-slot verifier](../../../benchmarks/runs/runtime-delivery-attribution/README.md) compared all original fields and evidence hashes with committed #284 observations. It confirmed 23 delivered parents, 16 starts before parent completion, 15 searches, one selected read, seven shell invocations, 20 completed and three failed terminal statuses. The deterministic tests exercise shared and zero/unknown delivery costs, late cells, missing terminal events, unsafe references and conflicting identities. [Published arm-level results and limitations on #225](https://github.com/mortenbroesby/astrograph/issues/225#issuecomment-7258390740).

Full CI reproduced a compatibility boundary that per-slot equality did not detect. The #274 manifest and #288 report pin the implementation file itself at SHA-256 `44aa3a3df16058f4e893d6ede7da80273a6368e298ecfd1b3b7f92f30f3667b9`. The final opt-in sibling entrypoint delegates directly to that immutable replay and verifies that the attribution scan observed the identical evidence hash. The existing private replay and #274/#284/#288 contracts are unchanged.

The first ordinary read-only verification left criterion 1.4 unverified because its per-slot expectations came from a candidate artifact and the synthetic suite needed temporary writes. An independently authored reference now reads each original inference and invocation payload, reconstructs the same per-slot groups without importing either replay, and checks them against the optional replay at runtime. Its source and output hashes and the disk-read-only synthetic suite are documented with the eight-slot command.
