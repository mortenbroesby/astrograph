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

## Recurrence during direct-caller integration

The direct-caller claim started on `04f0c70c`. Its acceptance inputs included a backlog page and a task checklist. The feature-parity decision changed those inputs while the implementation was in flight. Its allowed paths also excluded the native stdio fixture that advertises every MCP tool. The implementation reached submission at `f4e07dc7`, but updating the fixture or replacing the pinned requirements would exceed the original contract. The candidate remains preserved. [Submitted PR and regression evidence](https://github.com/mortenbroesby/astrograph/pull/459#issuecomment-7441907989) · [Feature-parity decision](https://github.com/mortenbroesby/astrograph/pull/455)

This required a successor contract and an owner archival receipt. The successor pins the direct-caller requirement and includes the single schema fixture. Its acceptance allows only the added caller schema and preserves all 31 earlier observations. Integration and independent verification of the successor remain pending. [Reviewed contract](https://github.com/mortenbroesby/astrograph/pull/460)

Restart attribution exposed a separate cost of an advancing main. Its first head passed independent verification, then needed a refreshed candidate after the handler contract merged. The diagnosis changed no product code. Compare the next approved contract's submissions and verification attempts with this one, and refresh against current main before spending a verifier attempt when GitHub already reports the head is behind. Exact-head verification remains required. [Attribution and candidate history](https://github.com/mortenbroesby/astrograph/pull/462)

PRs [#470](https://github.com/mortenbroesby/astrograph/pull/470) and [#471](https://github.com/mortenbroesby/astrograph/pull/471) each supplied a reviewed successor for one preserved #468 claim. Counted per case, each successor required zero new claim-bound human approval receipts. The old exhaustion message nevertheless directed a session to ask for approval. Actual chat prompt counts are unknown. The regression checks that both the executable recovery command and its read-only guidance require the approved claim, candidate and live PR head.

## Recurrence during Python excerpt delivery

The revised Python candidate passed independent verification before an unrelated controller merge moved main. The refresh preserved both product and test files byte for byte. It used another implementation attempt and another independent review. The latter reproduced the pinned FastAPI result but rejected its proof because it could not authenticate the locally built executable against the refreshed candidate. GitHub CI and external code review passed. [Preserved PR](https://github.com/mortenbroesby/astrograph/pull/480)

The reviewed successor built the executable and ran the pinned source assertions in the same hosted Rust job. The controller matched the job log to the exact candidate and independent verification passed all eight criteria. Compare the next base-only refresh with this case. Measure extra implementation attempts and elapsed time separately from the required fresh exact-head checks. [Successor contract](https://github.com/mortenbroesby/astrograph/pull/481) · [Hosted replay](https://github.com/mortenbroesby/astrograph/actions/runs/47574555864/job/145844786939) · [Integrated product](https://github.com/mortenbroesby/astrograph/pull/482)
