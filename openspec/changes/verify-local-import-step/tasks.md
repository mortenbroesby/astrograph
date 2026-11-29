## 1. Delivery and acceptance

- [ ] 1.1 Freeze an adapter fixture with two sibling exports, an aliased import, a quoted distractor and an unsupported computed target. Demonstrate the missing result.
- [ ] 1.2 Expose one verified step through stdio. Check exact bytes, confirmed relationship kind, unresolved cases and explicit omissions under a tight budget.
- [ ] 1.3 Retarget the import and repeat in two linked worktrees. Verify stale and fresh reads and score the step against the labeled behavior.

Implementation evidence (local candidate): `benchmarks/frontend-lab/local_import.py` follows the Birthday House `beamDistance` import through public stdio and verifies both endpoint bytes against the pinned oracle blobs. The earlier API exposed declarations and occurrences but no import-binding operation; this scripted step confirms the direct binding in one request. The replay also checks an alias, quoted distractor, divergent linked worktrees, CRLF and multibyte coordinates, unresolved re-export and missing destination, and a 320-byte omission. This measures a scripted direct relative import, not autonomous navigation or broader module resolution. Barrel exports and other unsupported resolution still need a separate fallback. The initial pre-change test was launched before implementation but compilation completed after edits, so it is not recorded as a failing baseline run.

For read-only verification, the prepared replay checks the immutable export, aliased retarget and explicit unresolved results in separate fixtures. Use the pinned Frontend Lab source repository as the second argument. For the prepared verifier workspace set FRONTEND_LAB_REPO=target/replay-review/frontend.git. Substituting target/replay-review/coordinate-shifted for the binary must fail the start-byte assertion on the import in inspection.tsx.

```sh
python3 -B benchmarks/frontend-lab/local_import.py target/debug/astrograph "$FRONTEND_LAB_REPO" --prepare target/replay-review/binding
python3 -B benchmarks/frontend-lab/local_import.py target/debug/astrograph "$FRONTEND_LAB_REPO" --prepared target/replay-review/binding
```

The CLI suite separately checks that an ignored module cannot make a same-name sibling look like a confirmed destination. Installed Codex launcher discovery is tracked as a follow-up in #317.
