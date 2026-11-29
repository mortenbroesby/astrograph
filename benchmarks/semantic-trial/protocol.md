# Semantic retrieval decision

Use the six distinct natural-language searches that succeeded in the two recorded Nemlig thumbnail refactor sessions. Preserve their wording. Treat them as six probes of one task. Failed maximum-hit requests, unavailable tools and signature-only citations are separate failure modes. Use the successful identifier follow-ups as controls. [Recorded queries](../nemlig-refactor/image-refactor/runs.json)

Freeze independent labels before replay. Source is the Git archive of Everyday Assistants 0780dc2d357f7c09751db156f3fdbbc922b42edb. Paths below are relative to apps/nemlig-assistant/src/. Credit only evidence contained in the returned passage. Score four groups: trace (two distinct connected source steps), renderer, Nemlig policy and regression. The following minimal anchors operationalize the original independent labels. Report the fraction of groups covered per query and the number of returned passages with no labeled anchor. An unlabeled passage may be relevant; separately inspect plausible alternatives and unsupported claims. All emitted byte slices must match live source.

| File | Inclusive anchor | Evidence |
|---|---|---|
| picker/product-viewer.tsx | 1803–1806 | trace and policy, validated thumbnail enters map |
| picker/viewer-page.tsx | 853–856 or 859–863 or 985–988 | trace, lookup or handoff |
| picker/components/product.tsx | 302–304 | trace and policy, validated fallback and alt |
| picker/components/product.tsx | 246–251 or 254–258 | renderer and regression, image or fallback branch |
| product-presentation.ts | 4–7 or 16–19 or 129 | policy, allowed origins or provider projection |
| product-presentation.test.ts | 138–143 | regression, disallowed image omitted |

Compare the current scanner (BM25 and exact declarations) with a local embedding candidate if baseline misses any group on a majority of description probes. Both mechanisms receive the same source files, 12-line passages for text retrieval, 4,096-byte maximum excerpt, up to eight distinct files and a 4,096-byte serialized tool result per query. The baseline prioritizes an exact declaration if present then lexical hits. Dense retrieval ranks the same bounded passages by normalized dot product. Also test reciprocal rank fusion with equal weights, offset 60, taking one passage per path. Preserve path and line tie-breakers. Include the path alongside the text for dense encoding. Use the already-installed local blink-code-16M-int8 snapshot fab6ed20c9564d7c2b285cabcb977b21544bcd2c. No remote source processing. Report index build time, warm query times, model bytes and raw float index size separately. Verify a negative source/coordinate case.

Prefer a separate held-out task before shipping if a candidate wins. Defer deployment if no material gain over the baseline on this task, regressions in named lookups, or insufficient independent tasks. A benefit confined to a single corpus warrants a replication experiment.
