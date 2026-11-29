## 1. Attribute actual Astrograph journeys offline

- [x] 1.1 Add opt-in attribution with validated private references, order-independent parent association and explicit uncertainty.
- [x] 1.2 Exercise direct/cell, shared, missing, unsupported, repeated and unsafe-reference fixtures; verify original default output.
- [x] 1.3 Reproduce all eight frozen #284 call records and digests, disjoint delivery groups, portable totals and out-of-order starts.
- [x] 1.4 Independently verify live retained receipts offline, publish scoped findings to #225 and record any unresolved coverage.


The read-only [eight-slot verifier](../../../benchmarks/runs/runtime-delivery-attribution/README.md) compared all original fields and evidence hashes with committed #284 observations. It confirmed 23 delivered parents, 16 starts before parent completion, 15 searches, one selected read, seven shell invocations, 20 completed and three failed terminal statuses. The deterministic tests exercise shared and zero/unknown delivery costs, late cells, missing terminal events, unsafe references and conflicting identities. [Published arm-level results and limitations on #225](https://github.com/mortenbroesby/astrograph/issues/225#issuecomment-7258390740).
