## Why

Developers need a direct caller feature in Astrograph that identifies which functions call a selected declaration. The pinned Express example shows that names alone can credit calls to an unrelated property.

## What Changes

Implement direct caller lookup for local named JS/TS functions. Return verifiable caller identities and call sites. Compare the resulting caller sets with independent source labels and the pinned comparator and qualify the supported alias cases.

## Capabilities

### New Capabilities

- `direct-caller-traversal` — report direct callers and their current call sites for a selected declaration.

### Modified Capabilities

None.

## Impact

MCP discovery and dispatch, Rust binding resolution and a source-graded replay. Track C explores edit comparisons separately.
