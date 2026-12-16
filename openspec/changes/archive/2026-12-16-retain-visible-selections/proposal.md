## Why

An agent can lose a current declaration while searching for another one.
[Area 4](../../../../comparisons/jcodemunch/budgets.md#invisible-results)
reproduced this after 32 searches that returned no handles.

## What Changes

Count only handles in the final bounded MCP search result against the
32-entry session history. Preserve ranking, byte accounting and stale refusal.

## Capabilities

### New Capabilities

### Modified Capabilities

- `selected-source` — Define which results consume retention slots.

## Impact

R11 affects response construction, selection retention and public MCP tests.
No CLI, schema, cache, source eligibility or session lifetime changes.
