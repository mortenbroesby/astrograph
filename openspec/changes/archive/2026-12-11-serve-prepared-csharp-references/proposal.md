# Serve prepared C# references

## Why

Astrograph can open the eShop Catalog route declaration, but developers still have to find its startup reference manually. An edit to a global import can invalidate that relationship while both endpoint files retain their original bytes.

## What Changes

- Extend the existing CLI and MCP reference lookup to follow a selected C# declaration through explicitly prepared compiler evidence for one project snapshot.
- Recheck source identity and show when the prepared project evidence is missing, stale, unsupported or incomplete.
- Exercise the ordinary eShop route, a project-level edit and the same-source jCodeMunch comparison. Preserve the existing frontend evidence path.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `semantic-references` gains exact C# references backed by prepared project evidence.

## Impact

Reference lookup consumes a bounded SCIP artifact and its preparation record through the standard Rust bindings. Tool setup supplies the evidence explicitly. Ordinary source reads continue to use the existing retrieval path. [Parent story](../2026-12-15-consolidate-tree-sitter-analysis/stories/dotnet-project-binding.md)
