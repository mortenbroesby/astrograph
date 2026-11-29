## 1. Delivery and acceptance

- [ ] 1.1 Freeze an adapter fixture with two sibling exports, an aliased import, a quoted distractor and an unsupported computed target. Demonstrate the missing result.
- [ ] 1.2 Expose one verified step through stdio. Check exact bytes, confirmed relationship kind, unresolved cases and explicit omissions under a tight budget.
- [ ] 1.3 Retarget the import and repeat in two linked worktrees. Verify stale and fresh reads and score the step against the labeled behavior.

Implementation evidence (local candidate): `benchmarks/frontend-lab/local_import.py` follows the Birthday House `beamDistance` import through public stdio and verifies both endpoint bytes against the pinned oracle blobs. The earlier API exposed declarations and occurrences but no import-binding operation; this scripted step confirms the direct binding in one request. The replay also checks an alias, quoted distractor, divergent linked worktrees, CRLF and multibyte coordinates, unresolved re-export and missing destination, and a 320-byte omission. This measures a scripted direct relative import, not autonomous navigation or broader module resolution. Barrel exports and other unsupported resolution still need a separate fallback. The initial pre-change test was launched before implementation but compilation completed after edits, so it is not recorded as a failing baseline run.

For read-only verification, the prepared replay checks the immutable export, aliased retarget and explicit unresolved results in separate fixtures. Use the pinned Frontend Lab source repository as the second argument. For the prepared verifier workspace set FRONTEND_LAB_REPO=target/replay-review/frontend.git. Substituting target/replay-review/coordinate-shifted for the binary must fail the start-byte assertion on the import in inspection.tsx.

```sh
python3 -B benchmarks/frontend-lab/local_import.py target/debug/astrograph "$FRONTEND_LAB_REPO" --prepare target/replay-review/binding
python3 -B benchmarks/frontend-lab/local_import.py target/debug/astrograph "$FRONTEND_LAB_REPO" --prepared target/replay-review/binding
python3 -B benchmarks/frontend-lab/local_import.py target/replay-review/coordinate-shifted "$FRONTEND_LAB_REPO" --prepared target/replay-review/binding
```

The first command creates fixtures and observes the retarget edit; the second only checks already prepared snapshots. The third is a deliberate negative and must fail the oracle import byte-range assertion. Local runs do not independently bind the binary to the candidate SHA or provide a hosted record of the live edit. The controller must supply the authenticated Rust job log from the companion workflow using the CI-built candidate, pinned export and newly linked worktrees before claiming that provenance.

The CLI suite separately checks that an ignored module cannot make a same-name sibling look like a confirmed destination. Installed Codex launcher discovery is tracked as a follow-up in #317.

Review correction: a public stdio regression reproduced `./game/` incorrectly confirming sibling `game.ts` even when `game/index.ts` exists. The direct-file step now declines directory spellings and interior normalization, and declines configuration chains containing resolution-changing options such as `moduleSuffixes` or `rootDirs`. Plain local JSON inheritance is followed within the checkout with bounded reads and cycle detection; unsupported, unreadable, or JSONC configurations remain unresolved. The regression covers inherited and direct suffixes with and without an empty fallback, and a plain inherited Bundler configuration that still resolves. The prepared Birthday House replay still confirms the pinned import and current retargeted endpoint bytes. This is a scripted binding check rather than a measurement of autonomous navigation; a broader resolver or manual inspection remains necessary for declined cases.
