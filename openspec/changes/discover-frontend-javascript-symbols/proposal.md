## Why

File outlines already locate supported JavaScript definitions. Known-file declaration lookup and checkout symbol search skip those files, so an agent that knows a name still needs to guess its path. This is the next discovery step in [frontend Story 1.3](../archive/2026-12-15-consolidate-tree-sitter-analysis/tasks.md).

## What Changes

- Make the registered JavaScript declaration subset discoverable by literal-file lookup, exact symbol search and ranked symbol search.
- Use the existing declaration index preparation and current source range handoff on the same supported dialects.
- Keep existing import and changed-symbol scope and reuse the current public commands.

## Capabilities

### Modified Capabilities

- `exact-declaration` includes the registered JavaScript declaration subset in its existing lookup and search workflows.

## Impact

Shared declaration eligibility and index preparation change. CLI and MCP keep their existing query and response shapes. Public tests cover scan, prepared cache, refreshed linked checkouts and exact byte evidence.
