## Context

The [epic comparison](../consolidate-tree-sitter-analysis/comparison.md) found that file outlines and ranges locate the original and moved JavaScript export, but both global symbol modes return zero rows. The comparison observed the active export and same-name decoy in the connected jCodeMunch runtime before the rename and only the decoy under the old name after refresh. That runtime's version remains unpinned.

## Decisions

- Use the dialect registered for the path when extracting symbols for known-file lookup, checkout-wide discovery or index preparation. Continue using the same Rust Tree-sitter extractor, byte spans and fresh source reads. Include the registered grammar in declaration cache identity. The existing key encodes module mode, JSX and declaration-file status, so ordinary JavaScript and TypeScript can share the same key for byte-identical input unless the grammar is added.
- Keep the TypeScript-only selection in the existing import and changed-symbol consumers. The discovery proof does not establish that their relationship or change policies can be broadened.
- Verify the source handoff using returned line coordinates through both public adapters. Exercise opaque selection staleness through the existing MCP selection interface.

## Verification

Record cold and unchanged prepared operation counts for the same source and query, then rename and move a JavaScript definition in a linked checkout. Use independent byte and line labels, same-name decoys, and named TypeScript and Python controls. Check the original checkout after the edit and distinguish partial coverage from a complete miss.
