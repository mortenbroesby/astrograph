## Context

Both adapters use the same Rust impact lookup. It sets a reason when discovery stops. The response formatter replaces that reason when the answer is too large. A developer reading the smaller response can miss that the analysis itself stopped.

## Goals / Non-Goals

Explain the available evidence and the remaining uncertainty. Preserve the supported subset, checkout freshness, request defaults and existing compatibility fields. Token accounting, new public controls and automatic retries are out of scope.

## Decisions

Carry the analysis stop through shared response formatting, including the smallest escaped MCP envelope. Identify the affected phase or unexamined scope without guessing file counts. Keep output omission independently detectable. Offer scoped search and binding inspection. Depth one still requires discovery.

Exercise the ordinary lookup and both renderings with a small internal test allowance. Verify public adapter wiring and preserve the existing pressure replay. A smaller synthetic limit makes the three outcomes deterministic without exposing a production override.

## Risks / Trade-offs

Extra fields can displace whole routes. Check serialized sizes including escaping at the minimum and exact boundaries. A stale snapshot invalidates previously verified routes even after a cutoff. The public fixtures cannot establish the cause of the private checkout report.
