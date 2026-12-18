## Why

[Issue #891](https://github.com/mortenbroesby/astrograph/issues/891) reports that a known TypeScript caller disappeared when discovery stopped. A public fixture also loses its caller at 512 KiB plus one byte. An agent needs the best verified answer and enough information to continue.

## What Changes

- Spend more bounded analysis time automatically on public relationship requests.
- Distinguish skipped sources, unresolved imports and incomplete scans from complete absence. Return a structured result when valid queries reach a scope limit.
- Test direct and forwarded callers together with overloads in a public synthetic workspace.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `verified-call-impact` — Extend bounded caller discovery and report consistent coverage across related queries.

## Impact

Local JS/TS navigation, CLI and MCP responses, tests and guidance. The existing unlimited visit option remains compatible. No new setting or dependency.
