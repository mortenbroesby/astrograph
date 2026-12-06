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
