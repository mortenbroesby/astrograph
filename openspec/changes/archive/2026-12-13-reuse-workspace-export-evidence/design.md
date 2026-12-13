## Context

Start with the [workspace repair controls](../../../../benchmarks/workspace-repair/controls.py) after retargeting and install the existing link. In entry.js replace the single call expression with 45 copies joined by ` + `. Insert a two-space-indented description property containing 3,000 é characters before exports and convert the package manifest to CRLF. On de232dd8 the 6,173-byte manifest caused the public MCP callee lookup to exceed 256 KiB. Only two references fit in 16,384 bytes. With an empty description all 45 calls and 19 references fit. One padded call succeeded.

## Goals / Non-Goals

Restore useful evidence in the same response. Preserve the existing single-call proof, selection identities and the complete current mapping. This synthetic stress case measures delivery. Agent effort, cost and patch success remain open in the [repair comparison](../../compare-workspace-agent-repairs/tasks.md).

## Decisions

Reuse the hierarchy's per-lookup binding check. Keep complete source for verification. Share the choice of evidence extent between the two loops. Derive a repeated span once per binding from the verified bytes, using the existing serde_json borrowed RawValue feature if needed. A borrowed top-level field distinguishes nested or quoted decoys without a second file read, custom parser or substring guess. Keep the whole manifest if uncertain. Count the emitted span before copying and preserve the existing escaped adapter accounting.

## Risks / Trade-offs

A consumer parsing every repeated excerpt as a complete package file will need to use the first proof or the map. Document this difference. Test distinct bindings and a second independent package layout. Unrelated metadata inside a large exports map can still exhaust limits. Preserve honest truncation or rejection. Do not silently drop a row's proof or add a new response indirection.
