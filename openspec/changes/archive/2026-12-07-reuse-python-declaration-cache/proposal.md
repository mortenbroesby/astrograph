## Why

Repeated Python symbol searches reparse unchanged files after restarting Astrograph. The installed ranked-search replay showed one parse and zero reused records on both Python requests. The TypeScript control parsed once, then reused its record without a parse. Both requests returned identical source evidence.

## What Changes

- Reuse persistent declaration records for Python exact-name and ranked searches in CLI and MCP.
- Preserve current declaration support, result coordinates, owner labels, coverage reporting and scan fallback.
- Verify restart and refresh with a controlled two-language checkout, including a same-size edit with restored modification time.

## Capabilities

### New Capabilities

### Modified Capabilities

- `local-index` covers the current Python declaration-search scope.

## Impact

Declaration extraction, cache identity and the existing post-response warmup. Public operations and supported source files retain their existing scope.
