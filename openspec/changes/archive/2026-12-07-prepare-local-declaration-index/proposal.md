## Why

A developer can reuse warm declaration records once a search has populated them. There is no explicit local command to prepare those records before the first investigation, or to tell how much of the checkout can be prepared. This is the next index lifecycle slice in #238 and the local indexing feature gap in #458.

## What changes

- Prepare the declaration cache for one current local checkout from the CLI.
- Report how many eligible current records were reused, written or left unprepared.
- Prove that a fresh CLI or MCP declaration search reuses the prepared records and still reads current evidence after edits.

## Capabilities

- Modified capability `local-index`.

## Impact

The CLI, existing declaration cache, and source discovery share the existing TypeScript and Python declaration scope. This changes neither automatic indexing policy nor the lexical cache policy. Remote indexing and cache deletion remain separate decisions.
