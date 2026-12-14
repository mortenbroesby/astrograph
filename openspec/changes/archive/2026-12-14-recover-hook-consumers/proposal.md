## Why

In [#735](https://github.com/mortenbroesby/astrograph/issues/735), a developer could open a TypeScript hook but could not identify known consumers before editing it. A small independent replay exposes two ways to miss a consumer even when the source is available.

## What Changes

- Preserve the budget for relevant bindings when finding references across many directories.
- Recover direct callers under the same pressure and follow one verified explicit relative named re-export in reverse.
- Explain partial coverage and give a next step when evidence runs out. Track unresolved forward calls separately until their source shape is known.

## Capabilities

### Modified Capabilities

- `semantic-references` — report exact direct and re-exported uses, including non-call reads.
- `verified-call-impact` — recover verified upstream calls while preserving second-hop evidence.

## Impact

CLI and MCP share local JS/TS binding analysis. Keep the current resource limits, source validation and operation names. No new index or dependency. This work belongs to [verified relationships](../../../../engineering/backlog/458.md#hook-consumers).
