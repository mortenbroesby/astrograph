## 1. Freeze checkout identity and expected source

- [x] Prepare two same-name linked TypeScript worktrees and label the exact
  before and after source for each root. [Fixture and observations](baseline.json)
- [x] Retain the matching jCodeMunch 1.108.501 observations for listing after
  restart and choosing the correct edited or untouched checkout.

## 2. Implement bounded local inventory

- [x] Record explicit preparation and return bounded, deterministic inventory.
- [x] Verify aliases, disabled or unavailable storage, partial preparation,
  missing or replaced roots, and omission at the response limit.
- [x] Use the listed root in fresh CLI and MCP and verify exact current
  source in both linked worktrees after the edit.

## 3. Deliver

- [x] Independently verify the locked installed candidate and required CI on the exact head.
  From the real default cache, list a current registration. With device and
  inode unchanged, a stale creation time must make the negative row unavailable
  and nonselectable. This is the expected passing result for that control.
- [x] Install the locked build from the actual merged revision and replay the same-checkout positive, label-swap negative and replacement controls.
- [x] Archive the supported scope in the existing parity inventory and keep
  scoped invalidation and GitHub URL intake tracked for follow-on delivery.

## Installed delivery replay

[PR #664](https://github.com/mortenbroesby/astrograph/pull/664) merged as
`7ba1f0be938fc98a5df905805cfb20d63498969f`. The [required CI run](https://github.com/mortenbroesby/astrograph/actions/runs/49022512730)
passed on `e9c4f644d40b881fd3eb9c2809efc9aac02d8a65`. The controller recorded independent
verification digest `d3e2d256a3ed34fe016ed1c140fe71aaa5f85e7651af65109cd8b43164f27bd9`. The build from the merged revision
was installed with Cargo's locked dependency versions. The installed
binary had SHA-256 `27b7c6a0ad3df4ccbd4bad50cbaa47812dc2e8966736020097774e2c282e5398`.

Two same-name linked TypeScript checkouts reopened the independently
labelled current source through CLI and MCP. The edited checkout
refreshed one record. The untouched checkout retained its shared content
records, including when started with a preexisting store. Swapped labels
were rejected. Publication during replacement left the new root absent
or unavailable. Removed explicit roots, working from home, Git staging
and reused-inode controls passed. The large listing was
16,304 bytes under the 16,384-byte default.
The explicit 320-byte control returned 231 bytes.

The [fixture](baseline.json) records the source revision, exact file bytes,
checkout layout and the same-source jCodeMunch observations. The merged
cache regression is runnable with
`cargo test --locked --test cache lists_a_prepared_checkout_after_a_fresh_process`.
The merged worktree suite exercises exact source with explicit preparation
through both public adapters.

The delivered scope is CLI inventory and explicit local root selection for
CLI and MCP. Scoped cache reset and MCP-native inventory remain open.
The direct GitHub URL comparison established equivalent source evidence
after a user-managed checkout of an exact commit. Local checkout is the
supported intake workflow. Astrograph-owned URL cloning is deferred.
