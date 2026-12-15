## R11

- [ ] 1.1 Reproduce the [invisible eviction](../../../comparisons/jcodemunch/budgets.md#invisible-results) through installed MCP and add a failing public regression.
- [ ] 1.2 Retain only final handles. Verify empty and partial results, visible FIFO eviction, exact sizing across a width change and stale refusals.
- [ ] 1.3 Obtain independent candidate acceptance and required checks on the submitted commit.

## Candidate control

Before editing production code, run
`python3 -B rust/tests/worktrees.py target/index-study/ag/bin/astrograph WorktreeSearchTests.test_selection_retention -v`
against the Area 4 install at `b9d36d9c024c733ea13b3a3b8b0e90d30190343b`
(SHA-256 `7d9eced43ec662cce2542edf3f5a4fdb05676a5bbd0a6cc3aefd68f994801e30`).
Retain the command, binary and test digests and failing west assertion in
`target/r11/baseline.log` for independent review. Repeat with the final test
if its digest changes. Use the hosted Rust log for the passing candidate.

## Merged replay

- [ ] 2.1 The R11 owner installs the clean integrated squash with `cargo install --locked --offline --path . --root "$install"` into a fresh directory. Record SHA and binary digest. Run `python3 -B rust/tests/worktrees.py "$install/bin/astrograph" WorktreeSearchTests.test_selection_retention -v`. Confirm west still reads exact bytes after 32 hidden east hits and expires on the 32nd later visible handle. Check partial output, width transition and stale refusals. Record the outcome under [R11](../../../engineering/backlog/174.md#context-roadmap) before retiring the task.
