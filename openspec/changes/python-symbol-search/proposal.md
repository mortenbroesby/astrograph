## Why

Python outlines identify methods and their owning classes, but exact symbol search and named-file lookup currently skip Python. An agent starting from a Python symbol name needs the same path from discovery to exact current source that TypeScript already has.

## What changes

- Find exact Python names across the checkout and within a known file using the existing Python outline subset.
- Open the chosen declaration after disambiguating same-named methods by class and source location.
- Preserve current-source verification and explicit omissions under result limits.

## Capabilities

- **Modified capability** — `exact-declaration` gains Python support for exact symbol discovery and retrieval.

## Impact

CLI and MCP share the current declaration-search and source-retrieval paths. The implementation reuses the Tree-sitter traversal already used for Python outlines.
