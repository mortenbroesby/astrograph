## 1. First use and restart

- [ ] 1.1 Prove the cold CLI and MCP journeys on original fixtures with no preparation command.
- [ ] 1.2 Verify registration, shared reuse and no redundant preparation across restarts.
- [ ] 1.3 Check disabled, unsafe and busy storage, protocol-only sessions, failed delivery, edits, reset and checkout replacement.

## 2. Default search behavior

- [ ] 2.1 Remove the continuation switch and test positive and negative guidance with default settings.
- [ ] 2.2 Verify tight byte budgets, source priority and unchanged public arguments.
- [ ] 2.3 Update user guidance for automatic local storage and optional refresh.

## Merged Replay

- [ ] 3.1 The #921 delivery owner builds the integrated squash with `cargo build --locked` and runs `python3 -X utf8 rust/tests/worktrees.py target/debug/astrograph -v ZeroConfigTests`. Confirm ordinary first use, shared reuse on restart, storage fallback and default bounded suggestions. Record results on #921.
- [ ] 3.2 Reconcile the CLI command table for automatic preparation, inventory and reset after the #918 documentation edit.
