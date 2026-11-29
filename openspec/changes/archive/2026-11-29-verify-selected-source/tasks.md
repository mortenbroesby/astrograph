## 1. Current source

- [x] 1.1 Implement a selected read bound to its worktree and source revision. Verify both duplicate declarations resolve to their respective bytes through the public adapter.

## 2. Changed source

- [x] 2.1 Exercise a same-length edit between discovery and reading. Verify the old handle reports stale and a fresh lookup returns the edited bytes.
- [x] 2.2 Record the fixture revision, verification commands and independent review in the implementation PR.

For the implementation trial, pass a checkout-scoped adapter to `benchmarks.selected_source.run_selected_source(open_adapter)`. The [scenario](../../../../benchmarks/selected_source.py) owns the fixture and compares normalized observations against the expected source bytes. Its [self-tests](../../../../tests/test_selected_source.py) exercise the verifier in CI. Check the delivery tasks above when the real adapter passes.

The public stdio adapter gate is `python3 benchmarks/selected_stdio.py target/debug/astrograph`. It also rejects foreign, expired and newly ignored selections.
