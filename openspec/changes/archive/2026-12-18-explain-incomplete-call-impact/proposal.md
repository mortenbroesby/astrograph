## Why

An empty caller list can mean that a function has no supported callers or that discovery stopped before reaching one. In [#891](https://github.com/mortenbroesby/astrograph/issues/891), developers need to tell which conclusion the evidence supports and where to look next.

## What Changes

- Identify incomplete caller analysis separately from omitted response rows, including when both occur.
- Preserve verified routes and give a concrete way to investigate the remaining scope without tuning limits.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `verified-call-impact` — distinguish a complete empty search from unfinished analysis on CLI and MCP.

## Impact

Shared Rust call-impact output, CLI guidance and public synthetic regression tests. Existing limits, explicit options, result bounds and freshness checks remain in force. Token budgeting is deferred.
