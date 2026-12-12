## Why

Local declaration and lexical records are shared by content. The documented
manual reset removes the shared databases. In the pinned local control, an
untouched checkout reused two declarations before that reset and had to
rebuild both afterward. A query already in flight can repopulate the
removed store after its response flushes. Existing exact source retrieval
continued to return each checkout's current bytes.

jCodeMunch 1.108.501 lists two explicitly prepared linked checkouts with
distinct identities. It invalidates one, keeps the other available, and
restores the selected registration on re-index. [Published workflow](https://github.com/jgravelle/jcodemunch-mcp/blob/dbaf2df562c866248f80ba4bd03377e89130f78f/USER_GUIDE.md#indexing--repository-management)

## What changes

- Add an explicit local CLI cache reset for one registered, current checkout.
- Preserve the other checkout's inventory and warm declaration and lexical
  reads. Use the existing `prepare-index` command to rebuild the selected
  checkout, and verify current source through CLI and MCP.
- Prevent pending publications from becoming valid in the checkout's new
  cache generation. Preserve scan-only behavior and expose unavailable,
  stale and incomplete outcomes.

## Capabilities

### Modified capabilities

- `local-index` adds registration-scoped invalidation and refresh.

## Impact

The cache remains private and disposable. The reset changes which derived
records the selected checkout can reuse. Physical storage reclamation and
direct GitHub URL intake remain separate decisions.
