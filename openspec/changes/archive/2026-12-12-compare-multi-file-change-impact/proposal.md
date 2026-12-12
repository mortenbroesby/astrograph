## Why

After a multi-file edit, an agent needs to know which implementations changed and which callers still rely on them. A current-only caller lookup misses relationships removed by the edit. The pinned fixture exposes that gap with a price call removed from an unchanged receipt path.

## What Changes

- Discover a bounded set of eligible Git-visible JavaScript and TypeScript changes in the active checkout.
- Report changed named functions and verified direct or second-hop callers from each source version, with exact versioned source evidence.
- Keep existing single-file changed-symbol lookup and current call-impact lookup available. Mark unsupported bindings, ambiguous declarations and work or response limits explicitly.

## Capabilities

### Modified Capabilities

- `verified-call-impact` compares routes from a pinned local commit and the live checkout for multiple changed implementations.

## Impact

The CLI and MCP share one bounded implementation using existing changed-symbol extraction and call verification. The existing [capability inventory](../../../../engineering/backlog/174.md#feature-set-parity) records broader resolution scope. [Fixture and comparison](baseline.json)
