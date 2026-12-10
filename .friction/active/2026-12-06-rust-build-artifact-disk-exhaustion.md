# Cargo reported success with an unreadable executable

## Observation and evidence

The Intel Mac ran low on disk during object stripping. Cargo exited successfully with a warning and left a non-executable 3,528-byte artifact at `target/debug/astrograph`. Tests that checked only whether the file existed tried to launch it and failed. The claim recovered by cleaning generated output for the Astrograph package and rebuilding, then checking that the executable started. The post-merge installed replay also needed space for the staged executable and passed after a package-scoped cleanup.

## Impact

Rust and worktree verification had to be repeated during one implementation attempt. The post-merge installed replay had one retry. The claim recovered without an owner intervention or relaunch.

## Context

- Date 2026-12-06
- Task `find-bounded-call-impact` on [#512](https://github.com/mortenbroesby/astrograph/pull/512)
- Submitted revision `706a03bce909ebe2e2b2233563f71b8d0aca8dac`
- Paths `target/debug/astrograph`, `tests/test_file_outline.py`, `tests/test_codex_launcher.py`
- Category local build recovery
- Severity medium

## Hypothesis

Object stripping encountered disk exhaustion after compilation. The file-exists precondition allowed a corrupted executable to reach downstream tests.

## Improvement and validation

Check that the generated CLI starts once before running dependent tests. Compare a successful command that leaves a non-executable artifact with a normal build and verify that the failure stops before the suites start.

## Resolution

Package-scoped cleanup and rebuilding recovered this claim. Automated detection remains open.

## Recurrence on declaration preparation

On [#593](https://github.com/mortenbroesby/astrograph/pull/593), the exact build succeeded in the owned shared Cargo target. Some local acceptance tests still looked for `target/debug/astrograph` in the worktree and returned 44 missing-executable errors. The same candidate binary was copied to the expected ignored path without a clean build. The local rerun had no test failures and the exact hosted gate passed. Checking the executable path each suite uses would catch this case before the expensive gate starts.

## Follow-up on #595

The previous declaration-preparation gate encountered 44 launch errors when Cargo used the owned shared target and local tests expected the executable under the worktree. On [#595](https://github.com/mortenbroesby/astrograph/pull/595), the same exact build was placed at the expected ignored path and started before the first local gate. The gate completed 401 product tests with no launch errors or test failures and the one expected macOS filesystem skip. The hosted gate independently passed. This measures the preflight on one follow-up candidate.
