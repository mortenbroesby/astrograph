## Decision

Select evidence after the existing lexical ranking has chosen a file. Compare the current passage with a small bounded set of overlapping or syntax-supported windows in the same live source snapshot. Prefer evidence that covers the useful query terms together in the condition, expression or short implementation. Preserve exact literal matches and explicit test or example scope. Retain the existing passage when alternate evidence is incomplete, exceeds the bounds or has insufficient support. Reuse existing syntax and token logic where applicable.

Keep the selected excerpt within existing line, source-byte and serialized result limits. Preserve a whole, exact source slice and derive all coordinates from it. Avoid changing how files rank, indexing new data or adding a new public mode.

## Verification

Freeze the queries and coordinates from clean pinned source before tuning. Under the original limit of three results and 4,000 serialized bytes, verify the FastAPI filtering condition and improved coverage on at least one held-out Zustand case. Preserve the completed dataclass, literal expression and explicit test-intent controls. Preserve the per-query ranked paths and verify UTF-8 bytes and line coordinates, encoded budget, persistent-index freshness and linked-worktree isolation. Retain all misses. The baseline and a shifted source slice are failing controls.

The [source and baseline labels](cases.json) include the seven frozen inputs, source and excerpt digests, exact bounds and observed coverage. The FastAPI replacement is a manual feasibility check. No selection policy or comparative improvement has been established.
