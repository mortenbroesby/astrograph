## Why

A developer who knows the relevant file but has no symbol name has to guess a search term or read the body to learn what the file contains. A bounded file outline adds an orientation step before an exact source read in the languages that already have dedicated parsers.

## What Changes

- Expose a file outline through Astrograph CLI and MCP for a literal path in the active checkout.
- Return current source-ordered names, kinds, parents and coordinates for supported top-level functions, classes and direct methods in JS/TS and Python.
- Let a developer use those coordinates to open the current source with the existing range reader.
- Report unavailable files, unsupported or invalid source, and truncated outlines explicitly.

## Capabilities

### New Capabilities

- `file-outline` shows the supported declarations in a known file and where to read them.

### Modified Capabilities

None.

## Impact

Shared Rust source access and existing Oxc and Tree-sitter parsing, the public tool schema, CLI dispatch, installed Codex discovery and navigation regressions. Repository-wide browsing and comparative measurements remain in the competitive roadmap.
