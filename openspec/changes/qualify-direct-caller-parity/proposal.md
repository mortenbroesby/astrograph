## Why

An existing client can ask jCodeMunch who calls a selected function. Astrograph currently rejects the same request. The pinned Express example shows that names alone can credit calls to an unrelated property.

## What Changes

Support the depth-one JSON caller request for local named JS/TS functions. Return verifiable caller identities and call sites. Compare the public request against the pinned comparator and qualify the supported alias cases.

## Capabilities

### New Capabilities

- `direct-caller-traversal` — report direct callers and their current call sites for a selected declaration.

### Modified Capabilities

None.

## Impact

MCP discovery and dispatch, Rust binding resolution and a source-graded replay. Track C explores edit comparisons separately.
