## 1. Find callers affected by a change

- [x] 1.1 Independently label the direct and second-hop callers in the pinned edit-chain pilot and a linked-checkout fixture with a cycle, an equal-length route, and a byte-identical retarget.
- [x] 1.2 Implement one CLI and MCP query that finds callers within two hops using the current call analyzer, one bounded scan, and exact declaration identities.
- [x] 1.3 Check both source revisions, direct-only results, deterministic shortest routes, the wrong peer and a shifted call-site coordinate.
- [x] 1.4 Exercise shared analysis and response limits, installed Codex discovery and evidence follow-up. Preserve direct callers, callees, references, and call paths.
- [x] 1.5 Pass independent source verification and exact-head CI, then replay the merged feature and update the capability inventory.

The merged CLI and MCP replay returned the exact direct and second-hop callers on all five pinned variants. A separate UTF-8/CRLF fixture preserved two distinct scoped declarations with identical symbol IDs. A live import retarget moved the verified routes to the byte-identical peer while the original checkout kept its own routes. Installed Codex discovered the operation, opened its exact call evidence, and followed the edited route. [Merged implementation](https://github.com/mortenbroesby/astrograph/pull/512) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47609740621)

Independent review rejected a product build whose call-site start moved by one byte. Exact byte boundaries kept whole routes and shared analysis limits reported partial coverage. Hosted Linux passed all 360 product tests, with one existing filename case skipped locally on macOS.
