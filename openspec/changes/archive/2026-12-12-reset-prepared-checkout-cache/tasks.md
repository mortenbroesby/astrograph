## 1. Freeze the local reset controls

- [x] Observe sibling cache loss under the existing manual reset and old
  publication after a search response was held during reset. [Observations](baseline.json)
- [x] Record same-source jCodeMunch scoped invalidation and rebuild behavior.
- [x] Pin the original shared, edited and unrelated worktree inputs, and
  preserve the positive and negative adapter replay recipe.

## 2. Implement scoped reset and explicit refresh

- [x] Select one current preparation and atomically invalidate its reusable
  records, leaving the sibling's registration and cache warm.
- [x] Rebuild the selected checkout with `prepare-index` and check current
  exact source through fresh CLI and MCP.
- [x] Fence pre-reset workers and registration publication. Verify missing,
  replaced, disabled, unavailable and repeated reset cases.

## 3. Deliver

- [x] Pass independent review of the installed exact candidate and required CI before integration.
- [x] Replay the locked build from the merged revision, record the supported
  workflow in #174 and #458 and keep storage reclamation, MCP-only inventory
  and direct URL intake scoped separately.

## Installed delivery replay

[PR #666](https://github.com/mortenbroesby/astrograph/pull/666) merged as
b2898f0ab856a2758c2302dfd1f0acff9e4eddcf. Exact [hosted CI](https://github.com/mortenbroesby/astrograph/actions/runs/49027012408)
passed on a1a59e4fb37bc3b5d5fbc9af13a7470a3fa941c8. The controller recorded independent
verification digest ac1f53790ec10e860b928f4c80bbd767b696282f5e43158fe058190876643376. The locked installation from the
merged revision had executable SHA-256 59d87c4200f06ec1c379ff3c43474594c0ed3a35e5e054e1f92ed1316522ad18.

On the [pinned fixture](baseline.json), reset the edited checkout and
prepare it again. The untouched sibling reused two lexical and two
declaration records, and fresh CLI and MCP reopened the correct exact
source on both sides. A queue of held search output could not warm the
post-reset scope. An overlapping previous preparation completed with an
unavailable registration and left the selected state unchanged.

Repeated resets and two separately reset roots each rebuilt cold. Moving,
replacing and restoring a prior checkout preserved its monotonic
generation. A corrupt registry made the affected checkout scan live
without writes. Disabled and unregistered selections preserved sibling
state. When a never-scoped checkout had unreadable identity metadata,
explicit preparation still filled its shared cache without registering
it. The read-only replay kept cache bytes unchanged and rejected
swapped source labels. The cache regression can be run with
`cargo test --locked --test cache resets_`.

The verified scope is one explicitly registered local checkout through
CLI reset and preparation, with current source through CLI and MCP.
MCP-native invalidation and inventory, direct URL intake and physical
storage reclamation remain outside this delivered scope.
