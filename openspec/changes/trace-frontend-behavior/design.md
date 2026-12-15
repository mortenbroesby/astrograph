## Context

Use the pinned [Frontend Lab probes](../../../benchmarks/frontend-lab/README.md) to distinguish a missing candidate, poor rank, an excerpt boundary and an unresolved relationship. Record the probe, candidate rank before truncation, returned span and expected source for each miss.

## Goals / Non-Goals

Cover a local TypeScript/React journey in Codex. Additional languages, whole-repository caller enumeration and hosted indexing are outside this change.

## Decisions

Reuse lexical search, parsed declarations and selected-source verification. Change ranking or excerpt selection if either explains the miss. Introduce relationship resolution only for a demonstrated gap. Start with one local named import and its export when that is the observed shape. Keep the retrieval operation callable independently of the MCP adapter.

## Risks / Trade-offs

A fix tuned to Canvas TV can pass while failing elsewhere. Freeze an independent feature and its evidence before tuning. Compare total tokens and elapsed time only for correctly cited answers.

## Open Questions

Which missing hop needs new resolution? Which minimum set of relationship kinds covers the held-out journey? Record the answer before approving parser or index changes.

## Evidence for selection and relationships

Use the [selection study](../../../comparisons/jcodemunch/studies.md#lookup) and the [relationship checks](../../../comparisons/jcodemunch/behavior.md) when interpreting an agent’s result. Keep candidate order fixed when comparing presentation. Count each response once and grade the connection between endpoints. Include an unrelated sibling export as a negative control. The [boundary tasks](tasks.md) retain the fixture requirements and the open false-attribution check.

## Preserve search evidence across the client boundary

The server puts search rows in the text result and coverage in
structured content. In the pinned Codex diagnostic, the provider received
only the structured object, so a successful search could show complete
coverage without giving Codex any source. Put the equivalent hit payload in
the model-visible structured result. For compact mode, preserve the encoded
result alongside its format identity and make the rows recoverable. Keep
the text fallback for existing MCP consumers.

Apply the same byte ceiling to the complete serialized result. Counting
both representations may reduce the retained prefix at tight limits.
Verify the actual candidate in both encodings and compare the retained
matches under the observed budget. Leave the direct CLI and the other MCP
tool response shapes alone. The live boundary check precedes the held-out
qualification and makes no comparative cost claim.
