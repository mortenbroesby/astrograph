# API design

[Function lookup](function-lookup.md) is the proposed first public contract. Record observable inputs, results, and error behavior here as the interface takes shape.

## Agent journeys

| Agent question | First response | Follow-up evidence |
| --- | --- | --- |
| Where is this named function? | Matching signatures with paths and locations, or the exact excerpt for a single requested definition | Select one of several declarations by its source handle. |
| Where do we decide when to invalidate cached results? | Ranked candidates with short matching excerpts and match reasons | Open the condition and the call site that exercises it. |
| What depends on this behavior? | Typed incoming or outgoing relationships with supporting locations | Read a reference in context. Report unresolved or unsupported edges. |
| Did my edit change the answer? | Fresh evidence for the current checkout or an explicit stale status | Requery after refresh. A handle for old bytes cannot silently resolve to new source. |

Start with two logical operations, discovery and reading selected evidence. The proposed launcher binds a session to one checkout root. A caller supplies a query and response budget for discovery, then selects handles and detail for reading. The first release can support exact names alone. Return a relative path, human-readable line interval, source fingerprint and match kind with each hit. Distinguish a complete empty result, partial coverage, stale evidence and a response truncated by budget.

A budget covers the serialized tool result including metadata. Declare the counting method. If the minimum response exceeds the requested budget, return a bounded diagnostic under the advertised protocol minimum. Avoid resending excerpts the caller already has when a handle suffices. Measure the cost of opening a handle again in clients that lose conversation context.
