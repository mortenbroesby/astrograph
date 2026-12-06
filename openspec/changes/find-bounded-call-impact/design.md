## Context

The [verified call path](../../specs/verified-call-path/spec.md) follows outgoing edges between selected symbols. Existing direct caller analysis already scans eligible live files, accounts for shared work bounds, and resolves supported relative named imports and local aliases. The missing workflow starts from one function and asks what can reach it.

## Goals / Non-Goals

**Goals:** Return independently verified callers within two hops, allow a direct-only request, and attach source evidence sufficient to inspect every returned route. Reproduce the pinned before-and-after edit chain and a retargeted import with byte-identical peers.

**Non-Goals:** Runtime impact prediction, file-level dependency traversal, new language support, broader references, and a persisted graph.

## Decisions

1. Reuse the bounded call hierarchy analysis and resolve candidate edges against the same checkout snapshots. Scan eligible sources at most once per query. Follow verified incoming edges only as far as the requested depth, using the existing source and analysis limits.
2. Identify functions by their checkout-relative path and declaration span. Keep one shortest route per caller, select equal-length paths deterministically, and preserve the source bytes and coordinates for every returned edge. Keep distinct declarations separate even when their content matches. Recheck retained source before publication.
3. Bound the number of callers and final serialized response. Deliver only whole evidence rows and make coverage limits visible. Reuse existing source utilities and validate CLI and MCP through their public entry points.

## Risks / Trade-offs

A complete two-hop answer may require checking all eligible source files because the upstream caller is initially unknown. Shared analysis limits give the query a predictable ceiling. Report incomplete coverage when relevant candidates cannot be verified or rows cannot fit, and retain reproducible negative cases for stale, ambiguous, and unrelated targets.
