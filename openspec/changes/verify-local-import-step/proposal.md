# Verify one local import step

## Why

A relevant file can contain multiple exports. A cross-file explanation needs evidence for the specific binding the caller selected.

## What Changes

Propose one vertical slice for a relative named TS/TSX import, including a local alias, leading to a directly exported declaration.

## Capabilities

### New Capabilities

- `local-import-evidence` covers this slice.

## Impact

Rust retrieval, stdio adapter and acceptance fixtures under #175.
