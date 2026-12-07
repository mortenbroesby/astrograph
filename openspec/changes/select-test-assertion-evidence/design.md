## Baselines

The pinned Zustand query ranks `tests/persistAsync.test.tsx` first and includes its matching test title at line 309. Both adapters return lines 301–312 and miss the required assertions at 342–346. Substituting that exact source slice fits the same 4,000-byte budget while retaining all ranked files. The original invoice fixture independently labels the assertions in the matching async test at lines 21–22 and marks the adjacent test's assertion as the wrong destination. Both adapters currently return lines 1–12 there. [Source labels](cases.json)

## Implementation boundary

The search already separates within-file evidence from ranking. Use the registered Tree-sitter parser for the bounded path after file ranking. Restrict the new option to explicit test intent and a test title anchored by the selected excerpt. Follow the literal title to its own inline callback and choose exact assertion source within that callback. Ignore assertions owned by the adjacent or nested test. Keep existing literal and production-code selection. Expose the result through the existing hit and response shape.

A candidate must preserve original response and per-excerpt limits, exact line and byte ranges, current source and linked-worktree isolation. Unsupported syntax or missing assertions use existing evidence behavior.

## Checks

Replay the pinned missed assertion case and six retained positive labels without changing ordered paths or budgets. Also run the original invoice fixture under both adapters, reject a neighboring assertion and replay a source edit in one linked checkout. Reuse existing product fixtures, gates and installed tool discovery. The scope is a product code change with targeted evidence.
