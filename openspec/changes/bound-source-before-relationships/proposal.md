## Why

Source ranges attach optional verified relationships before either adapter checks its serialized response budget. The [measured Restart requests](baseline.md) parse three files even when the exact range alone exceeds that budget and the response can only offer a shorter retry.

## What Changes

- Apply the adapter's existing encoding and byte budget to the exact source range before optional relationship analysis.
- Preserve exact source, retry coordinates, eligibility, and the existing verified relationship and omission behavior for fitting ranges.
- Keep the improvement under [frontend Story 1.4](../archive/2026-12-15-consolidate-tree-sitter-analysis/tasks.md), alongside the separate non-UI relationship and JSX draft decisions.

## Capabilities

### Modified Capabilities

- `source-range` can reject over-budget base evidence before syntax-dependent enrichment.

## Impact

The shared exact range and response path change. CLI and MCP continue using their existing wire shapes and adapter-specific serialized bounds.
