## 1. Freeze the local reset controls

- [x] Observe sibling cache loss under the existing manual reset and old
  publication after a search response was held during reset. [Observations](baseline.json)
- [x] Record same-source jCodeMunch scoped invalidation and rebuild behavior.
- [ ] Pin the original shared, edited and unrelated worktree inputs, and
  preserve the positive and negative adapter replay recipe.

## 2. Implement scoped reset and explicit refresh

- [ ] Select one current preparation and atomically invalidate its reusable
  records, leaving the sibling's registration and cache warm.
- [ ] Rebuild the selected checkout with `prepare-index` and check current
  exact source through fresh CLI and MCP.
- [ ] Fence pre-reset workers and registration publication. Verify missing,
  replaced, disabled, unavailable and repeated reset cases.

## 3. Deliver

- [ ] Pass independent review of the installed exact candidate and required CI before integration.
- [ ] Replay the locked build from the merged revision, record the supported
  workflow in #174 and #458 and keep storage reclamation, MCP-only inventory
  and direct URL intake scoped separately.
