## R11

- [x] 1.1 Reproduce the [invisible eviction](../../../../comparisons/jcodemunch/budgets.md#invisible-results) through installed MCP and add a failing public regression.
- [x] 1.2 Retain only final handles. Verify empty and partial results, visible FIFO eviction, exact sizing across a width change and stale refusals.
- [x] 1.3 Obtain independent candidate acceptance and required checks on the submitted commit.

## Candidate control

Before editing production code, run
`python3 -B rust/tests/worktrees.py target/index-study/ag/bin/astrograph WorktreeSearchTests.test_selection_retention -v`
against the Area 4 install at `b9d36d9c024c733ea13b3a3b8b0e90d30190343b`
(SHA-256 `7d9eced43ec662cce2542edf3f5a4fdb05676a5bbd0a6cc3aefd68f994801e30`).
Retain the command, binary and test digests and failing west assertion in
`target/r11/baseline.log` for independent review. Repeat with the final test
if its digest changes. Use the hosted Rust log for the passing candidate.

## Merged replay

- [x] 2.1 The R11 owner installs the clean integrated squash with `cargo install --locked --offline --path . --root "$install"` into a fresh directory. Record SHA and binary digest. Run `python3 -B rust/tests/worktrees.py "$install/bin/astrograph" WorktreeSearchTests.test_selection_retention -v`. Confirm west still reads exact bytes after 32 hidden east hits and expires on the 32nd later visible handle. Check partial output, width transition and stale refusals. Record the outcome under [R11](../../../../engineering/backlog/174.md#context-roadmap) before retiring the task.

### Evidence

[PR #793](https://github.com/mortenbroesby/astrograph/pull/793) integrated
`125414c91a984190ec23eb43dfd151fe2481a289` as
`d0613d95c84099f953aa40e1db1b57e571aaa1c7` with the same tree.
The final public test failed on the pinned old server at the west read.
A substituted invalid handle exposed a weak stale control during review.
The revised test requires the correct east excerpt before each refusal
and rejects that substitution. Independent verification accepted both
criteria. [Hosted CI](https://github.com/mortenbroesby/astrograph/actions/runs/49682828597)
passed both Mac jobs and Linux checks including the byte-filename cases
skipped locally on macOS.

Installed the squash on Intel macOS with Rust 1.90.0 using the command
above. Binary SHA-256
`9aa0c3f46a95a91310e2d3797a12b6e10926ffb0c8b1f6b0e6995c2b811d797c`.
The named test passed. Zero visible rows consumed zero slots, one of two
consumed one, and visible successor 32 evicted west. Edited, expired
and foreign handles returned stale without excerpts.

The [Area 4](../../../../comparisons/jcodemunch/budgets.md#invisible-results)
six-file control also returned west bytes [7, 53) on lines 2–4 after
32 empty east results. Each empty result used 193 of 320 bytes.
In fresh sessions issue the indicated number of east-only selection
searches, then search all six with the same query. Repeat with exact
and one-byte-short limits. Complete compact UTF-8 result sizes matched
between the candidate and installed squash.

| Prior single hits | Exact cap, six hits | One byte less, five hits returned |
| ---: | ---: | ---: |
| 15 | 1454 | 1315 |
| 16 | 1456 | 1317 |
| 255 | 1466 | 1325 |
| 256 | 1468 | 1327 |
