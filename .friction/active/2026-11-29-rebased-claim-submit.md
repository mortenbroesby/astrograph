# Submitting a claim after main advances

## Observation and evidence

PR #246 targeted main after #244 added a native stdio test. CI checked out the candidate head, which predated the test. The Apple Silicon job built the release executable and then exited when Python could not open `rust/tests/native_stdio.py`. [Run 46246274427, job 141294026434](https://github.com/mortenbroesby/astrograph/actions/runs/46246274427/job/141294026434)

## Impact

The candidate needed a rebase and another CI run. The separate historical replay claim had already started from an earlier commit. An ordinary controller submission after rebasing would include the upstream native-test paths in the diff against its original contract base and reject those paths as outside the benchmark contract.

## Context

- Engineering controller under #240 and benchmark replay under #237.
- Comparison point bfa7ba78f66c4a3451226793af01acc57e2beea3.
- Affected files include `engineering/runner.py` and `engineering/runner_test.py`.

## Improvement and validation

The disposable linked-worktree test starts a real claim, advances its default branch outside the write scope, and exercises plain and refreshed submission. A GitHub CLI fixture supplies the current default branch tip. The refreshed path checks ancestry, pinned requirements and the candidate's scoped changes. It records the original contract base, reviewed integration base and observed upstream tip. A later unrelated main commit can land during candidate verification.

Run `python3 -B -m unittest discover -s engineering -p runner_test.py -k rebased_submission`. The previous controller rejected the new flag. The validation includes a feature-only integration base, missing ancestry, changed linked requirements, expanded write scope, an empty delta and a similarly named out-of-scope file.

## Resolution

The first live submission and its exact-head CI run will establish whether the workflow resolves this interruption for the historical replay claim.

## Recurrence during platform parity

At head `37de2bd4`, #307 had eight successful checks. Plain submission included 36 changed paths from the original base. Refreshed submission correctly rejected a changed acceptance input. The parity contract pinned the whole backlog, where two unrelated benchmark entries had changed. The two files touched by the parity patch had identical parent blobs on both bases. [Recovery evidence and ownership](https://github.com/mortenbroesby/astrograph/issues/314#issuecomment-7259058761)

For a future parity contract, pin the platform-specific acceptance document and keep scheduling links in alignment metadata. In the disposable rebase test, change an unrelated priority row and expect submission to succeed, then change a platform acceptance requirement and expect rejection. The active claim retains its original inputs. Record the recovery result here after integration.
