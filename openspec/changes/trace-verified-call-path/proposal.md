## Why

A developer checking how one selected function reaches another has to join a series of single-hop results. On the existing edit-chain fixture, the public tool takes two requests to provide the verified route from `dispatch` through `checkout` to the current payment function.

## What Changes

- Expose one bounded CLI and MCP call-path query between two selected JavaScript or TypeScript functions.
- Return a path of verified call sites and declarations with exact current source coordinates, including across supported relative named imports.
- Report when the supported search is exhausted, a bound stops it, or evidence is unresolved.
- Preserve the existing direct call and reference results.

## Capabilities

### New Capabilities

- `verified-call-path` traces a bounded sequence of statically resolved calls between known declarations.

### Modified Capabilities

None.

## Impact

Shared Rust call and binding analysis, CLI and MCP tool discovery, installed launcher coverage, and exact-source verification.
