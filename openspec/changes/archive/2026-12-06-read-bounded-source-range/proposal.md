# Read a known source range

## Why

An agent that already has a path and line range needs a direct way to verify a citation or inspect an edit. Search can locate a file and selected reads can retrieve a declaration, but neither directly reads arbitrary lines in a known file.

## What Changes

- Expose the same bounded range read through MCP and the native CLI.
- Return exact current source with its checkout-relative path, inclusive line numbers and half-open byte offsets.
- Return explicit outcomes for unavailable source, invalid ranges and insufficient output budget.

## Capabilities

### New Capabilities

- `source-range` lets callers read exact lines in the active checkout from a known path.

### Modified Capabilities

## Impact

Adds one read-only operation to each adapter. Uses the shared Rust source reading and response budget behavior. Applies to eligible UTF-8 files across languages and honors the checkout's existing ignore rules.
