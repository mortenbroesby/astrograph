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

## Navigating from a question to source

These are observable capabilities for the stages after the lexical pilot. CLI and MCP callers should be able to follow the same evidence using discovery and selected reads. Tool names and indexing technology remain open.

| Agent action | Required result | Acceptance example |
| --- | --- | --- |
| Check coverage and orient within a checkout | Identify the selected root, indexed scope and known gaps. Evaluate bounded repository and file outlines as a way to choose a declaration. Compare them with ranked candidates and selectable handles. | Scope an outline to the picker directory. Open the handler from its file outline. If analysis skipped a file, expose that gap when reporting results. |
| Find an implementation | Accept an exact name or a description of behavior. Show the path, enclosing declaration where available, and reason for each match. | Two handlers share a name. Selecting the second returns its exact bytes. For a query without either name, score whether the responsible handler appears within budget. |
| Follow a relationship | Identify the origin, destination when resolved, relationship kind and source expression establishing the connection. For a computed target, return the known source site and its unresolved status. Keep file imports, textual mentions and resolved symbol uses distinguishable. | A module imports two exports but calls only one. Only the called declaration may be reported as a resolved callee at that site. An ambiguous target stays unresolved. |
| Assemble task context | Accept selected handles and a serialized response budget. Return exact excerpts with provenance, group overlapping ranges, and identify evidence omitted for space. Keep ordering reproducible for the same snapshot and request. | At a tight budget return a handle for an omitted hop when space permits. With enough room, include both the picker decision and the draft update. Verify each excerpt against the pinned checkout. |
| Resume after an edit | Expose coverage and freshness for the selected worktree. A read through an outdated handle reports staleness and supports a fresh lookup. | Rename the update function. Following the old handle must disclose the edit. A new lookup must cite the renamed source before the journey passes. |
