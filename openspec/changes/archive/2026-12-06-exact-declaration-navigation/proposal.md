## Why

Agents investigating or changing a known declaration need its current definition before tracing relationships. MCP declaration search accepts an exact name but its file filter is a glob. On a checkout containing `[id].ts` and `i.ts` with the same declaration name, passing `[id].ts` as the filter returned `i.ts`. CLI lexical search also returned a file that merely mentioned the name. An exact identity at the requested file is the next building block for tracing references and change impact. [Competitive code intelligence intake](../../../engineering/backlog/458.md)

## What Changes

- Add exact declaration lookup by literal checkout-relative path and case-sensitive name to the public CLI and MCP adapters.
- Return exact source for a unique match, report multiple matching declarations and preserve evidence bounds and explicit coverage.
- Verify the same operation after edits in independent linked checkouts. Preserve current source access and existing declaration search.

## Capabilities

### New Capabilities

- `exact-declaration`: Retrieve current source for a declaration identified by its name and known file.

### Modified Capabilities

None.

## Impact

Reuse the Rust declaration extractor, current-source reader, checkout traversal constraints, adapters and response budget handling. The first implementation covers existing declaration parser formats. A subsequent slice can use an identified declaration to check incoming references and outgoing dependencies against independently labelled source.
