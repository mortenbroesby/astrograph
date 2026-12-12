## 1. Reproduce the gap

- [x] Reproduce the relative import retarget through installed Astrograph CLI and MCP and record the independently labelled paths and the focused jCodeMunch reference. [Baseline](baseline.json)

## 2. Compare the direct binding

- [x] Extend the existing comparison to verify one direct imported destination on both the pinned commit and active checkout. Attach exact caller and destination evidence for each version.
- [x] Check original and retargeted JavaScript and TypeScript, including same-name decoys, line-only edits, the untouched linked checkout, old and live destination contents that differ, and a resolution input present only in one snapshot.
- [x] Check unavailable or ambiguous destinations and bounded output in both adapters. Preserve the existing same-file behavior.

## 3. Deliver

- [x] Pass independent exact-head checks, merge and replay a locked install. Record this scope and the remaining cross-file gaps in the existing parity inventory.

## Installed delivery

[PR #648](https://github.com/mortenbroesby/astrograph/pull/648) merged at
`4a6fc6dd60fe2a9e33a2f2952f01527d32f7c4a3`. [Exact hosted checks](https://github.com/mortenbroesby/astrograph/actions/runs/48989308228)
and independent verification `6ad178f4a2da` passed.

The locked install reports one redirect for the original JavaScript and
TypeScript relative import retarget on CLI and MCP. The replay verifies both
exact call sites, destination ids, and the original and current excerpts.
The same tests cover the alias, UTF-8/CRLF line shift, unchanged sibling,
unrelated function, two candidate call sites, missing destination and
invalid configuration in the historical or live snapshot. At 320 bytes
both adapters flag truncation without emitting a partial redirect.
The same-file comparison and 31 frozen MCP observations still pass.

A controlled HEAD advance after the first commit read changed the
committed version of the old declaration during the request. Both adapters
kept the old declaration's exact bytes and the original commit identity.
The focused worktree replay is available through
`python3 -B rust/tests/worktrees.py BINARY -v -k test_call_chain`.

The pinned comparator evidence remains in [the baseline](baseline.json).
This scope covers one explicit relative named import from the selected
entry. Cross-file package exports, re-export chains and transitive
comparison remain open.
