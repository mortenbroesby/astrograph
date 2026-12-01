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

## JCodeMunch comparison

Source inspection at commit `42935709115e8b74b0b5f33164360785912c79e4` changed three decisions. These observations describe implementation choices. Client accuracy and cost still need measurement on the same tasks.

- Follow the imported name through a selective re-export when supported. A file can re-export several unrelated components. Confirming every leaf would produce false links. For a staged implementation, returning an explicit unresolved hop is acceptable until named re-exports are supported. [Importer resolution](https://github.com/jgravelle/jcodemunch-mcp/blob/42935709115e8b74b0b5f33164360785912c79e4/src/jcodemunch_mcp/tools/find_importers.py)
- Require a verified syntax span for a confirmed import. JCodeMunch can locate an import line by the first quoted occurrence of its specifier. An earlier string literal can match that heuristic. Test Astrograph with that distractor and use the existing TS/TSX parser to identify the actual import. [Reference lookup](https://github.com/jgravelle/jcodemunch-mcp/blob/42935709115e8b74b0b5f33164360785912c79e4/src/jcodemunch_mcp/tools/find_references.py)
- Distinguish a verified import from a runtime invocation. For a computed target, retain the known source site and state the limit on resolution. JCodeMunch tests this disclosure for Python dynamic imports. Use a TS/TSX fixture to establish Astrograph's own behavior. [Dynamic boundary tests](https://github.com/jgravelle/jcodemunch-mcp/blob/42935709115e8b74b0b5f33164360785912c79e4/tests/test_find_importers_discloses_the_dynamic_boundary.py)

## What the whitepapers clarify

The March 8 technical report describes a progression from structural discovery to symbol metadata to a byte-addressed source read. Its large reductions measure the context returned for focused retrieval relative to broad reads. For Astrograph the actionable question is whether a compact list of candidates helps Codex pick the correct next step from an ordinary behavior description. Reuse the existing selection handles and verified reads for this experiment. Introduce a file outline only if the trials show callers need surrounding structure to choose a candidate. [Technical report, sections 3–5 and 9](https://github.com/jgravelle/jcodemunch-mcp/blob/42935709115e8b74b0b5f33164360785912c79e4/jcodemunch_whitepaper.pdf)

The companion benchmark compares syntax-aligned retrieval with a fixed-chunk pipeline on three frameworks. Its search-then-fetch accounting repeats some chunks. Its Vue study also reports a drop in individual-export F1 from 93.3% to 64.1% despite lower cost. For our experiment, hold candidate order fixed when comparing result presentation, count each actual response once, and grade the connection between endpoints. Two relevant symbols can both be present while the claimed behavior between them is wrong. Include a same-file sibling export as a negative control. [Benchmark paper, sections 6–8](https://github.com/jgravelle/jcodemunch-mcp/blob/42935709115e8b74b0b5f33164360785912c79e4/benchmarks/whitepaper.md)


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
