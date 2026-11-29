## 1. Unified entrypoint

- [x] 1.1 Inventory the migrated suites and freeze their actual interfaces and record compatibility.
- [x] 1.2 Implement task discovery and dispatch to the existing historical, fresh-native and paired resource workflows.
- [x] 1.3 Verify two deterministic replays, one genuine native record, fake-client routing, paths with spaces and malformed or failed comparisons.
- [ ] 1.4 Independently repeat the documented positive and negative journeys and record any gaps on #237.

The controller owns independent review and recording remaining suite gaps on #237. The catalogue covers the five migrated interfaces; other benchmark scripts still require their existing commands.

Alignment trial at base `9aaad88a99f025eee74291340d8ce30c861119b7`: `python3 -B benchmarks/harness.py list` initially exited 2 because the file did not exist. After implementation it exits 0 and lists six operation routes, their inputs, output kinds, environments and process requirements without a provider. The focused tests replay the same historical output twice and exercise a controlled native client, rather than a paid call. Users still need the owning runner's help and suite documentation for detailed flags and workflows outside the catalogue. This is an availability check, not a timed usability study or evidence of client quality or cost savings.

The previously missed extension check initially failed because no test existed. The documented read-only unittest invocation now checks help, listing and an in-memory example route together. The saved inventory body matches its pinned digest offline; publication requires the separate online check described in the benchmark README. This checks reproducibility of the reviewer action, not reviewer behavior or elapsed-time improvement. Independent verification and publication evidence remain with the controller.
