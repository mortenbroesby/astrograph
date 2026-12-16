## Context

`bounded_hits` remembers every snapshot before rendering and trimming the
ranked rows. Each call can therefore evict an older selection even when the
caller receives no handle.

## Goals / Non-Goals

Preserve the most recent 32 returned selections in order. Keep the existing
source and session checks. Delivery means inclusion in the final tool result.
There is no transport acknowledgement or persistent history.

## Decisions

Let the store produce the real opaque handles for sizing. Let the response
builder decide which survive and commit those entries in order after fitting.
Keep pending snapshots request-local. Predicting a fixed width fails when the
hexadecimal suffix grows. Undoing evictions would require keeping a second
copy of displaced history.

## Risks / Trade-offs

A trimmed suffix can corrupt FIFO accounting even if the empty case passes.
Count a partial response by its visible rows and check both sides of eviction.
Exercise exact and one-byte-short budgets across a width change using the
complete compact tool result. Revert the runtime patch to roll back. Restart
discards session state as usual.
