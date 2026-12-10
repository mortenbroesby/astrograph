## Context

The pinned cancellation search returns the correct file and lines 13–21. The required fact is the condition at line 11 together with its one multiline return through line 15. The five-line complete branch fits in the preceding excerpt's byte and line limits. The pinned exact one-line TypeScript expression and literal Python argument already resolve.

## Decisions

After file ranking, consider the complete condition and one direct action when syntax establishes they belong to the same overlapping Python branch. Require exact current whole lines, preserve the original matched terms, and use the existing byte and line ceilings. Keep the existing excerpt for unsupported, ambiguous, oversize or explicit expression cases. Use the existing tie rules for competing evidence where applicable. Returning more rows, changing file ranking and applying the policy to other language grammars are outside this slice.

## Verification

Run the pinned baseline and fixed candidate through CLI and MCP at the same result and wire limits. Verify the condition and complete action, the exact expression and literal controls, cached versus scan-only source and path order, and a linked-checkout edit. Keep the multiline TypeScript seam miss visible for a separate implementation.
