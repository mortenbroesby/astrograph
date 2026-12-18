# Rust fuzz verification

## Candidate verification

- [ ] Exercise strict JSON and byte ranges on original seeds, prove shifted coordinates fail and verify stable checks on the reviewed candidate.

## Merged Replay

- [ ] The #947 delivery owner runs `bash fuzz/smoke.sh` and `bash fuzz/negative.sh` at the controller receipt’s merge commit. Require both clean targets to finish, the shifted coordinate to fail specifically and the same input to pass unchanged. Link evidence on #947.
