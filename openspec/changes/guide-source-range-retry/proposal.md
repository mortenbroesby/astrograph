## Why

An ordinary investigation asked for the first 240, 180 and 140 lines of a 117-line hook before reaching a successful read. Across the retained Restart and Bass cases, four reads exceeded EOF and three exceeded the excerpt limit. The current rejection signal gives no bounds for the next request. Exact local replay found a valid complete-line prefix for all seven captured requests.

## What Changes

- Include the start and end lines of a shorter retry when an eligible source range exceeds the current file or excerpt limit and a nonempty prefix of whole lines fits.
- Preserve the rejection status, reason, and source-withholding behavior. Use the same response metadata through CLI and MCP.
- Keep exact inclusive reads, verified handler connections, checkout isolation, and the final serialized response budget.

## Capabilities

### Modified Capabilities

- `source-range`: Provide actionable retry coordinates for rejected eligible ranges.

## Impact

Shared source-range reading and its CLI and MCP response documentation. Verify the captured requests before and after the change using the existing offline replay. Keep ordinary Restart citation completeness open.
