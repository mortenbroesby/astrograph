## Context

The [pinned Astrograph baseline](baseline.json) records the original export and a renamed definition shifted to later lines in the same JavaScript file. Both file outlines report the expected coordinates, while known-file lookup returns unsupported coverage and both checkout-wide symbol modes return zero rows through CLI and MCP. The regression will add a separate path move. The [epic comparison](../archive/2026-12-15-consolidate-tree-sitter-analysis/comparison.md) records the initial jCodeMunch observation and tracks qualification of the edited comparison.

## Decisions

- Use the dialect registered for the path when extracting symbols for known-file lookup, checkout-wide discovery or index preparation. Continue using the same Rust Tree-sitter extractor, byte spans and fresh source reads. Include the registered grammar in declaration cache identity. The existing key encodes module mode, JSX and declaration-file status, so ordinary JavaScript and TypeScript can share the same key for byte-identical input unless the grammar is added.
- Keep the TypeScript-only selection in the existing import and changed-symbol consumers. The discovery proof does not establish that their relationship or change policies can be broadened.
- Verify the source handoff using returned line coordinates through both public adapters. Exercise opaque selection staleness through the existing MCP selection interface.

## Verification

Record cold and unchanged prepared operation counts for the same source and query, then rename and move a JavaScript definition in a linked checkout. Use independent byte and line labels, same-name decoys, and named TypeScript and Python controls. Check the original checkout after the edit and distinguish partial coverage from a complete miss.
