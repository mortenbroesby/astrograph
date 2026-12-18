## Why

A developer should get useful next steps on the first search and reusable source analysis on the second session without configuring Astrograph. Today the first agent must know a preparation command and an experiment flag.

## What Changes

- After delivering an ordinary source result, automatically prepare and register the checkout in the private local cache. Keep explicit preparation as a refresh command.
- Make verified MCP search continuations and retry guidance standard. Remove the runtime experiment switch. Preserve ranked evidence, coverage and byte limits.
- Keep the operational cache bypass, storage override, diagnostics and live fallback. Exclude Unlimited Budget, new parsers and remote services.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `local-index` covers first use, reuse, discovery and reset for automatically prepared checkouts.
- `search-result-budget` covers default next actions and evidence priority.

## Impact

CLI and MCP retrieval, preparation coordination, checkout inventory and MCP search responses change. Private storage can now contain the selected root path and derived records after ordinary use. The first short-lived process may take longer to exit while bounded work completes.
