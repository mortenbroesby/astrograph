## Why

Search can rank the correct test and show its title while omitting the assertions that establish behavior. This happens on the pinned Zustand missing-migration question and a separate original fixture with adjacent async tests. In both, the required assertion lines are farther down the callback.

## What changes

- For an explicit test query, select a bounded assertion span owned by the test whose title the ranked excerpt identifies.
- Preserve exact source bytes and coordinates and keep the existing file order and response limits.
- Use the existing excerpt when the test, relevant assertions or a bounded span cannot be established.

## Capabilities

- **Modified capability** — `search-source-coverage` gains assertion-aware evidence inside a supported matched test.

## Impact

CLI and MCP share the same within-file selection. Reuse the registered Tree-sitter parser and existing search and response bounds.
