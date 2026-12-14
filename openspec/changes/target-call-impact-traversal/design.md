## Context

The target loads first. Sorted paths then share an analysis budget. The analyzer collects named nodes, builds bindings and charges further whole-tree passes even for files with no relationships.

## Goals / Non-Goals

Recover the exact caller in both orders by default. Allow an explicit deeper scan when useful work exhausts visits. Preserve supported language semantics, ordering, snapshots and independent limits. This change does not broaden import resolution or guarantee complete runtime reachability.

## Decisions

- Use the existing checked Tree-sitter parse and charge the initial traversal. Identify inert files conservatively from syntax during collection. For example, an empty export and plain numeric constant declarations need no binding or edge passes. Keep source for final validation. Unknown syntax, possible imports, export conflicts, calls and dynamic scope take the normal path. Filename or target-text filters could discard aliases and upstream calls.
- Store the visit policy on the request. Omission and false mean four million visits. True removes only this counter. The response describes the active policy even on early exits. No retry or global switch.
- Exercise small cases in routine tests and replay the 1,602-file fixture separately on a release build. Add meaningful syntax to pressure files to distinguish actual exhaustion from the irrelevant-work regression.

## Risks / Trade-offs

- A permissive filter can erase unresolved edges. Check malformed source, aliases, named forwarding and second hops against normal analysis.
- Removing the visit cap can increase CPU time. Keep byte, file, edge, depth, resolution, freshness and output checks in both modes. A partial result cannot establish absence.

## Migration Plan

Ship the optional flag and MCP property together. Revert the isolated impact changes if parity or evidence fails. No persisted state changes.
