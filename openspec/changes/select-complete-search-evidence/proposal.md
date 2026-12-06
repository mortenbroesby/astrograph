## Why

Search can rank the right file and still return the wrong part of it. A source-labelled FastAPI query about dictionary filtering found `fastapi/encoders.py` first but returned lines 301–312, after the condition at lines 288–297. Replacing just that excerpt with exact source fit the same 4,000-byte response budget and retained all three paths. Separate pinned Zustand questions found the relevant files but missed the labelled migration branch, hydration completion, and missing-migration test assertions.

## What changes

Improve how the shared search path picks one bounded excerpt within an already ranked file. Evaluate a bounded window around a useful source expression, condition or implementation against the current passage. Preserve useful exact literal queries, explicit test or example intent and exact source ranges. A result can retain the current passage when a stronger bounded excerpt cannot be established.

## Impact

Current CLI and MCP search share the improvement. Search ranking, index storage, checkout isolation, and the public request and response shape still apply. The planned work is an implementation with an independently labelled source regression. The broader agent comparison remains in the existing qualification queue.
