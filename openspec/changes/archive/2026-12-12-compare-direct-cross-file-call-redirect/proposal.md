## Why

The existing parity inventory documents cross-file edit comparison as open. A developer checking a local import edit can resolve the live callee, but the same-file comparison reports zero changes and partial coverage when that import retargets a call. This is reproducible on an ordinary JavaScript fixture with two exports that share a name.

## What Changes

- Extend the existing bounded CLI and MCP call-chain comparison for one supported direct call from a selected JavaScript or TypeScript function to a relative named import.
- Identify the old and new declaration with exact versioned source evidence when the direct call redirects.
- Qualify unchanged, line-only, ambiguous or unavailable, and linked-checkout cases.

## Capabilities

### Modified Capabilities

- `call-chain-changes` gains direct relative-import redirect comparison.

## Impact

The existing source reader, binding analysis, response cap, and user entry points carry this change. The work belongs to the existing [feature inventory](../../../../engineering/backlog/174.md#feature-set-parity) and [competitive work](../../../../engineering/backlog/458.md#capability-assessment).
