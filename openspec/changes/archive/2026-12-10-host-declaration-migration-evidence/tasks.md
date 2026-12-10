# Tasks

- [x] Add change-gated native Intel and Apple Silicon jobs to engineering verification and confirm the jobs run on the support PR.
- [x] Build and execute the exact head on both hosts. Check the compiler, binary architecture and digest, frozen stdio observations and exact declaration source.
- [x] Regenerate and verify the predecessor cache row on a hosted runner. Exercise the support-head reuse case and the shifted-coordinate rejection.
- [x] Verify and link the exact-head job logs through the existing evidence path before integrating the support change. Hand the workflow back to the migration owner for the candidate-specific rebuild and cache-upgrade evidence.

The native support workflow was integrated at `983645b1`. Its independent exact-head receipt is in the controller ledger. The subsequent declaration cutover merged at `ced9b889`. [Support PR](https://github.com/mortenbroesby/astrograph/pull/545) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47651877385) · [Product cutover](https://github.com/mortenbroesby/astrograph/pull/543)
