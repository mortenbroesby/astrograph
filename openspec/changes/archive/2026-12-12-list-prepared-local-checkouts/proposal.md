## Why

Astrograph can prepare and refresh the declarations of a selected local
checkout. After restart the user still needs to know its path. Two linked
worktrees can share cached content and have different live source, so a
repository name or Git common directory cannot select either one.

On two same-name linked TypeScript worktrees, Astrograph reuses both
identical records and writes just one after a single-file edit.
jCodeMunch 1.108.501 lists both worktrees across a restart and uses distinct
selections to retrieve their differing source. [Fixture and observations](baseline.json)
[Published workflow](https://github.com/jgravelle/jcodemunch-mcp/blob/dbaf2df562c866248f80ba4bd03377e89130f78f/USER_GUIDE.md#indexing--repository-management)

## What changes

- Publish a bounded local CLI inventory of checkouts explicitly prepared in
  the configured private cache.
- Provide the exact canonical root of each current checkout so a fresh CLI
  invocation or MCP process can select it using its existing root argument.
- Surface missing, replaced, partially prepared, unavailable and omitted
  records explicitly.

## Capabilities

### Modified capabilities

- `local-index` adds prepared-checkout inventory and verified root selection.

## Impact

The cache keeps its content and parser keys. The inventory records checkout
state without changing live-source verification, the one-root MCP process
boundary or its tool offer. Scoped invalidation and direct GitHub URL intake
remain separate acceptance items in the existing parity inventory.
