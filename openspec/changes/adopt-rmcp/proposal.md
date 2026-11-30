## Why

The owner selected the official Rust MCP SDK for production so upstream maintains protocol dispatch and transport as MCP evolves.

## What Changes

Route the installed Astrograph server through rmcp. Retain the single npm installation, existing tool names and checkout-scoped retrieval.

## Capabilities

### New Capabilities

- `mcp-transport`: Serve Astrograph over stdio through the official Rust SDK.

### Modified Capabilities

None.

## Impact

Rust binary, locked dependencies and integration checks. Publish through the existing release process.
