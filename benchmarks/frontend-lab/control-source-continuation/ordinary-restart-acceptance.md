# Ordinary Codex acceptance for Restart and Bass

**Stopped.** Both Restart answers cited two of six required facts. Bass cited four of five. Each answer identified the active implementation and made factually correct material claims under the independent rubric. All three lacked complete source support.

| Checkout | Facts cited | Exact evidence delivered | Astrograph MCP calls | Shell calls | Provider input / output tokens |
| --- | ---: | ---: | ---: | ---: | ---: |
| Restart, original | 2/6 | 5/6 | 10 | 0 | 113,525 / 1,160 |
| Restart, edited | 2/6 | 6/6 | 8 | 0 | 90,954 / 1,253 |
| Bass, original | 4/5 | 5/5 | 13 | 0 | 132,398 / 1,117 |

Eight of the nine uncited facts had already reached the model as exact source. The original Restart run missed delivery of the hook return. The edited run received that return in a declaration response and omitted its citation. Both Restart answers omitted the button binding and input release despite receiving exact source for both. The Bass answer omitted the link to the active grid rule despite receiving it.

All three sessions started with Astrograph search and continued with Astrograph MCP. None selected import following or call hierarchy. Bass made one failed search with a limit of 20, then issued a different query with a limit of 10. The other 30 tool calls completed. No shell fallback was observed. The three attempts took 142 seconds in total and used 336,877 input tokens, including 254,720 cached tokens, and 3,530 output tokens. Cost per grounded success is undefined because no attempt met the grounding criterion. This run establishes no comparative savings.

## Next product step

Prototype one compact, citable relationship at the point where ordinary Codex already discovers the Restart handler. Include the active import and exact hook return when the relationship is verified. Keep payload limits and the existing unresolved result for ambiguous targets. Verify that the source is still correct after the import edit and that nearby controls do not acquire a Restart relationship. Use the existing MCP flow. The observed adoption and citation gaps make clearer evidence at the point of discovery a better next test than extending the excerpts.

## Verification

The run used the merged source from [#495](https://github.com/mortenbroesby/astrograph/pull/495), installed Codex CLI 0.162.1, the three existing plain questions, and a frozen source catalogue and rubric. The independent pre-dispatch review checked the exact runtime and slot pins and matched the host isolation receipts. It accepted only after the launch script was bound to the freeze. Each slot had one reservation and one completed attempt.

A separate reviewer graded shuffled verbatim answers using the existing source rubric and no tools. The exact source destinations were replayed against the frozen labels before joining the authenticated provider-visible tool outputs. The citation negative used the identical line 116 bytes in the inactive hook on edited Restart. The source oracle accepted the active file and rejected the inactive one.

All six pinned Astrograph tools appeared in each first provider request. Codex's provider adapter removed five kinds of schema metadata, including numeric bounds and defaults, while preserving names, descriptions, argument names, types and required fields. The wire offer was identical across all three runs. Tool attribution requires a provider-issued call, its paired native terminal receipt, and an identical output in a subsequent provider request.

The [machine-readable record](ordinary-restart-acceptance.json) contains the checkout-relative fact labels, authenticated citations, selected tools, capture hashes, and all-attempt usage. The raw prompts, answers, grades and provider captures remain private. The [approved OpenSpec](../../../openspec/changes/archive/2026-12-06-verify-ordinary-restart-citations/tasks.md) covers this three-attempt acceptance check.

## Scoped acceptance replay

From the checkout at the approved revision, the local replay ran the existing grade join and regenerated the published JSON from authenticated capture manifests and exact citation projections. The regenerated evidence matched the published record. The replay checked all 34 byte intervals across the 17 required fact labels, verified the runtime pins, and rejected the inactive-hook citation. The first interval check counted the terminal newline. The corrected replay follows the existing label definition, which excludes that newline.

These replays require the retained private capture and independent review. The published record includes their digests and the exact label coordinates. The effect of compact relationship evidence on ordinary citations remains open.
