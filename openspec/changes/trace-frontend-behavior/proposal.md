## Why

A developer should be able to describe a frontend interaction and ask where to change it. On the frozen Canvas TV task, four lexical probes recovered two of four required steps. The adapter and final-row condition were missing. Native Codex later passed twice. This gives us a reproducible failure and a meaningful baseline.

## What Changes

- Diagnose both missing hops at the public stdio boundary, then address the first demonstrated cause.
- Let Codex discover a starting point and follow individual TS/TSX relationships with exact source evidence.
- Verify the journey after an edit and on an independently labeled feature. Use paired ordinary Codex sessions to decide readiness for daily use.

### Features for daily use

| Developer question | Target feature |
| --- | --- |
| Where does pressing Down on the last row get handled? | Start from a behavior description and find candidate TS/TSX handlers without a filename or symbol name. |
| Which handler actually runs, and where does it update state? | Follow supported relationships across components, adapters, local import aliases and named re-exports. Cite the source expression that establishes each step. |
| Can I inspect just the evidence for this step? | Select the relevant declaration and read its exact source within the response budget. Identify omitted evidence when the trace exceeds that budget. |
| How far can we verify this path? | Show the last verified step and the source site of an ambiguous or computed destination so the developer knows where investigation must continue. |
| I changed the import on this branch. Where does it go now? | Repeat the trace against the active worktree, detect stale selections and cite the updated destination. |

Exact declaration reads and stale-selection checks exist today. This change extends their usefulness to discovery and cross-file traces. Compact candidate descriptions and file outlines are design options under evaluation.

## Capabilities

### New Capabilities

- `behavior-tracing` covers discovery, evidence for cross-file steps and post-edit navigation.

## Impact

The first delivery is a benchmark diagnosis. Later slices may change Rust retrieval and MCP output. Existing search, selection, coverage and serialized-budget contracts apply. The task queue owns execution approval.
