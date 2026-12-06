## Why

A developer inspecting a selected function needs to see where the binding is used as a callback or value before changing it. The existing call hierarchy covers calls. In pinned Express, the selected `logerror` declaration is bound into a callback even though it has zero direct callers.

## What Changes

- Expose verified identifier references to a selected JS/TS function in CLI and MCP.
- Verify same-file uses and uses through supported relative named imports against the active declaration, including explicitly renamed imports.
- Return exact source locations and binding evidence and report partial or unresolved coverage.
- Keep existing call hierarchy behavior and use the exact source reader to inspect a reference when needed.

## Capabilities

### New Capabilities

- `semantic-references` identifies where a selected binding is used in the active checkout.

### Modified Capabilities

None.

## Impact

Shared Rust navigation, existing Oxc binding analysis and local import resolution, MCP tool discovery, CLI dispatch, installed Codex coverage and source-integrity verification.
