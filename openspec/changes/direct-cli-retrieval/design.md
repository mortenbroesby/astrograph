## Context

Agents can run a local process and inspect JSON. Each invocation owns its checkout selection and reads current source bytes.

## Goals

Support direct discovery of a symbol, retrieval of its occurrences and following a relative import. Preserve native stdout and exit conventions for existing callers.

## Decisions

Use the current directory by default and accept an explicit checkout with --root. Use the shared Rust operations and their bounded result logic. Put machine-readable JSON on stdout and argument or execution diagnostics on stderr. Keep session handles within the persistent server. Preserve paths and exact byte offsets.

## Risks

CLI argument validation and output shaping can drift from the MCP implementation. Compare both boundaries on a generated checkout and after an edit.
