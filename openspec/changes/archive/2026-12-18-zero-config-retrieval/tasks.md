## 1. First use and restart

- [x] 1.1 Prove the cold CLI and MCP journeys on original fixtures with no preparation command.
- [x] 1.2 Verify registration, shared reuse and no redundant preparation across restarts.
- [x] 1.3 Check disabled, unsafe and busy storage, protocol-only sessions, failed delivery, edits, reset and checkout replacement.

## 2. Default search behavior

- [x] 2.1 Remove the continuation switch and test positive and negative guidance with default settings.
- [x] 2.2 Verify tight byte budgets, source priority and unchanged public arguments.
- [x] 2.3 Update user guidance for automatic local storage and optional refresh.

## Merged Replay

- [x] 3.1 The #921 delivery owner builds the integrated squash with `cargo build --locked` and runs `python3 -X utf8 rust/tests/worktrees.py target/debug/astrograph -v ZeroConfigTests`. Confirm ordinary first use, shared reuse on restart, storage fallback and default bounded suggestions. Record results on #921.
- [x] 3.2 Reconcile the CLI command table for automatic preparation, inventory and reset after the #918 documentation edit.

## Evidence

[Product PR #924](https://github.com/mortenbroesby/astrograph/pull/924) passed independent review and [hosted checks](https://github.com/mortenbroesby/astrograph/actions/runs/50280068731). Both Mac jobs exercised the installed binary. The Linux gate passed all 511 product tests including the filename case skipped on local macOS.

[Replay on ea20f593](https://github.com/mortenbroesby/astrograph/issues/921#issuecomment-7838684386) passed all seven first-use checks. Ordinary CLI and MCP use each yielded one registered checkout and two shared exclusions in the next process. Explicit refresh reused four records. The CLI command table now describes the automatic path.
