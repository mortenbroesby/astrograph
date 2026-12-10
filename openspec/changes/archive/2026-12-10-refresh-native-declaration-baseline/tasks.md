## Native comparison

- [x] Pin the first verified post-retirement Tree-sitter build and observe the exact predecessor cache row from its installed executable.
- [x] Replace the active native comparison producer. Verify the supported dependency set, key, payload and checksum.
- [x] Preserve the full native replay, grammar evidence, frozen declaration output, cold and warm cache checks and shifted-coordinate rejection.
- [x] Review and merge the exact candidate, then record the hosted evidence in the retirement scope.

## Merged verification

[PR #638](https://github.com/mortenbroesby/astrograph/pull/638) integrated at `2fa088b5be011801e933822a5cca3744304fda52`. The two native jobs passed on exact candidate `e2c1fc7b` in [Engineering verification](https://github.com/mortenbroesby/astrograph/actions/runs/48657350916). The reference for the controller's accepted independent review is `720e2a4d`.

The Apple Silicon job built the pinned Tree-sitter predecessor from its lockfile. Both resolved graphs reported 154 packages and the retired dependency guard passed. The candidate rebuilt once and retained the predecessor row, then reused the candidate row and agreed with a cache-disabled lookup. The comparison matched 454 pinned grammar cases and 2,880 continuation cases. Both native jobs accepted the original coordinates and rejected the shifted control. The original migration row remains a fixed worktree fixture.
