## Why

A developer can follow a verified local workspace export to its current implementation, but the existing before-and-after call comparison omits a redirect caused by editing the package export map. In the archived workspace fixture, editing the former implementation after a retarget leaves the requested behavior unchanged.

## What Changes

- Extend the existing CLI and MCP call-chain comparison for one supported ESM named call through a literal local workspace package subpath.
- Show the committed and current destination with exact caller, declaration and export-map evidence.
- Preserve partial coverage for unsupported exports, uncertain package identity and unavailable source.

## Capabilities

### Modified Capabilities

- `call-chain-changes` gains direct redirects through a supported local workspace export.

## Impact

This closes the next source-navigation gap in the existing [parity inventory](../../../../engineering/backlog/174.md#feature-set-parity) and supports the [package-boundary coding journey](../../../../engineering/BACKLOG.md#priority-index).
