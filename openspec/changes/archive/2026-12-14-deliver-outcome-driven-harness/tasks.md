# Deliver an outcome-driven harness

A developer must be able to trace a real action from failure through independent review to merged behavior or a justified stop. [Decision rules and incidents](design.md) · [Required behavior](specs/engineering-coordination/spec.md) · [Delivery record](../../../../engineering/BACKLOG.md#delivery-and-recovery--167)

The seven stories ran as separately approved contracts. The [closeout](#epic-closeout) reconciles their evidence and records the owner's exception for 3.3. The missing raw verification remains [open in the backlog](../../../../engineering/BACKLOG.md#focused-trial-raw-verification).

## 1. Stable identity for candidate evidence

As an independent reviewer I can report what I observed without transcribing the contract. First contract `controller-stable-criterion-ids` in [the queue](../../../../engineering/tasks.json).

[Implementation and independent review](https://github.com/mortenbroesby/astrograph/pull/685) · [496 passing Linux tests](https://github.com/mortenbroesby/astrograph/actions/runs/49132520667/job/151138705820) · [Receipt and selection controls](https://github.com/mortenbroesby/astrograph/blob/e0976f79582d1a92c6cc6a9336a520a4e4de337f/engineering/runner_test.py#L1922)

The controller accepted all three criteria at `2b292919` and recorded integration at `e0976f79`. Both trees match. The independent replay rejected stale pins and incomplete evidence.

- [x] 1.1 Reproduce #642 with a shortened legacy criterion and show exact legacy text passes.
- [x] 1.2 Validate opt-in rows at selection. Reject blank, duplicate and mixed definitions before a claim.
- [x] 1.3 Inspect the generated verifier prompt for every frozen ID and full criterion, including quotes and line breaks.
- [x] 1.4 Exercise the generated response schema with ID-only references and both exact pins.
- [x] 1.5 Accept a complete evidenced report without copied prose and reject missing, duplicate and unknown rows.
- [x] 1.6 Reject a different contract with the same IDs, a different head, blank evidence and every non-passing status.
- [x] 1.7 Exercise the integration receipt check, legacy qualification and existing gate on the exact candidate. Link independent replay.

The [first live opt-in](https://github.com/mortenbroesby/astrograph/pull/689) passed on its first verifier attempt at `4cfee847`. The three source IDs matched the frozen contract digest and the integration receipt binds squash `ab641b89`. That delivery left the full workspace repair journey for a later trial.

## 2. A review that can actually finish

As an implementer I can tell what must work before merge and which evidence is owed afterward.

Contract [`controller-stage-delivery-evidence`](../../../../engineering/tasks.json) covers 2.1–2.3. It builds on the [stable-ID integration](https://github.com/mortenbroesby/astrograph/pull/685). Use the [checkout declaration](design.md#declare-evidence-before-reserving-work) as the positive control. Contract `controller-resume-merged-replay` covers 2.4–2.5. See the [replay handoff](design.md#resume-a-merged-replay).

[Implementation #690](https://github.com/mortenbroesby/astrograph/pull/690) integrated at `855ea159b44430f196c342e2066cfaaf4402ab04`. [Exact-head verification](https://github.com/mortenbroesby/astrograph/actions/runs/49138153587) exercised the historical plans and the replacement control.

- [x] 2.1 Recreate the #654 and #660 circular plans and demonstrate rejection before the first charged attempt.
- [x] 2.2 Show that a locked candidate install is admissible and that incidental mentions of earlier merges do not trigger rejection.
- [x] 2.3 Reject a plan with no candidate action or no observable counterexample. Demonstrate a valid checkout selection plan.

## Actual Merged Replay

- [x] 2.4 Track the actual squash replay in OpenSpec with the owner, revision and expected result. Resume it after interruption.

  **Replay owner** The delivery coordinator for `controller-resume-merged-replay`.

  Save the full claim UUID from the owning controller's `status` before integration. After `integrate` records the receipt, record its full candidate and `merge_commit` SHAs here. In a fresh linked workspace in the same clone, use that `merge_commit` as `APPROVED_HARNESS` and [install the reviewed merged controller](../../../../engineering/controller.md#start-the-trusted-controller). Set `CLAIM_UUID` to the saved actual claim UUID and run the installed controller.

  ```sh
  python3 -I -B "$control/runner.py" diagnose --claim "$CLAIM_UUID"
  ```

  Expect `reason` to be `integrated` and `merged_replay.status` to be `bound`. Match the reported owner, candidate, PR and full merge SHA to the archived claim and integration receipt. Check that the pointer identifies this `actual-merged-replay` section and that `checklist_revision` matches the archived claim base. Record the observed result with the revision and evidence link.

  Leave 2.4 unchecked if the receipt is incomplete, the pointer differs or replay is interrupted. Append the failed observation and next action under this item. Preserve the integration receipt and append the successful observation before checking the item after a retry. The candidate gate uses the disposable replay fixture. This live check starts after integration.

  **Observed by the delivery coordinator** After [#693](https://github.com/mortenbroesby/astrograph/pull/693) integrated candidate `e9d98bb2d8b1de462147bf24d425eea9bcb11ec7` as `07117091dfea4c23fab39108534f22a7ec468549`, the controller installed from that squash diagnosed the archived claim from a fresh linked workspace. It returned the archived owner, exact PR, candidate and squash, and `bound` for this section at `7413ec45af5e6f7c44371b9de7e49bc7e3acaec0`. The ledger, receipt and clean workspace were unchanged.

- [x] 2.5 Simulate a failed merged replay. Verify integration history survives and the product journey remains open.

[Candidate tests](https://github.com/mortenbroesby/astrograph/blob/e9d98bb2d8b1de462147bf24d425eea9bcb11ec7/engineering/runner_test.py) and [hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/49141202900) exercise the simulated failure. A missing marker left the item open. The retry read checkout A from the same squash, preserved the failure through archival and left the receipt intact. Independent review repeated the diagnostic from six linked workspaces. This fixture simulates hosting. The live diagnosis above used the actual merge.

## 3. Correct decisions from negative evidence

As a maintainer I can distinguish expected refusal, a product defect, an invalid run and a valid stopped experiment.

Contract [`review-replaced-checkout-refusal`](../../../../engineering/tasks.json) covers 3.1–3.2. See the [historical review](design.md#what-happened-on-the-checkout-review) and [merged check](#checkout-refusal-replay). Contract [`verify-public-focused-stop-evidence`](../../../../engineering/tasks.json) covers 3.4–3.5. See the [public replay](#public-stop-record-replay).

- [x] 3.1 Replay #662 with a replaced checkout. Verify unavailable and nonselectable passes only when observed.
- [x] 3.2 Make the stale checkout selectable and then omit the probe. Require distinct failure and missing-evidence decisions.
- [x] 3.3 Close the epic check under the owner-approved [evidence exception](#owner-exception-for-33). Authenticate the original independent stop verdict and replay the public evidence with zero new reservations. The original obligation to reauthenticate every consumed slot and the stop rule from raw inputs remains [unchecked](../../../../engineering/BACKLOG.md#focused-trial-raw-verification).

  The original acceptance required replaying #677 offline from preserved evidence with zero new reservations and authenticating every consumed slot and the stop rule. The original benchmark owner and delivery coordinator need the dispatch plan, reservation and terminal records, trace payloads, blind grades, runtime and corpus pins. The temporary checkout is gone. On December 13 the owner confirmed there was no known backup and asked to keep fresh verification open. All four historical slots remain consumed. Resume raw verification only if the original inputs are recovered.

- [x] 3.4 Reject a substituted digest, missing attempt and unsupported qualification. Verify stopped cannot unlock qualified-only work.
- [x] 3.5 Show an invalid request separately from product performance in the disposition. Link the benchmark preflight work in #682.

## Checkout Refusal Replay

The merged observation belongs to 3.1–3.2.

**Replay owner** Delivery coordinator for `review-replaced-checkout-refusal`.

Before integration, save the actual claim UUID from the owning controller. After integration, use the installed reviewed controller from a fresh linked workspace in the same clone to run `diagnose --claim "$CLAIM_UUID"`. Match the archived candidate and PR, confirm `merged_replay.status` is `bound`, and match the checklist section `checkout-refusal-replay`. Record the full actual `merge_commit` from the receipt.

In a disposable checkout at that exact revision, install the locked Astrograph build. Reopen exact labeled source from the intended member of two same-name checkouts. Replace it at the same path and use a fresh CLI process to observe the unavailable, nonselectable row and selectable sibling. Grade the observed refusal, a selectable-row substitution and an omitted probe as passed, failed and unverified respectively. Retain the installed binary digest and output so a fresh reviewer can reproduce the distinction.

Record the owner, revision, observation and next action under this item. Preserve a failed attempt and leave the item unchecked until the expected replay passes. The integration receipt remains the record of candidate delivery.

**Observed by the delivery coordinator** [#696](https://github.com/mortenbroesby/astrograph/pull/696) integrated `95973ebcc1a008e6ca77635f31c2cfd238a00bc9` as `87b60fca3b0060e76dcef46c9afb1923d9cfa647`. The [candidate checks](https://github.com/mortenbroesby/astrograph/actions/runs/49143639249) and fresh merged checkout exercised the inventory journey. The installed squash returned both current marker excerpts at the expected byte ranges. The replaced root was unavailable and nonselectable and the sibling remained selectable. The [grader](../../../../engineering/replay_prepared_checkout.py) returned passed, failed and unverified for the actual refusal, selectable substitution and omitted probe. Installed binary SHA-256 `5e5ec61e87e7ebaf0e71bbe2d91950916e542f36feab65ce5aae08610ad6327b`. The merged controller recovered this section and the exact receipt without changing the ledger. The separate historical birth-time probe remains unverified.

## Public Stop Record Replay

The public replay belongs to 3.4–3.5.

**Replay owner** Delivery coordinator for `verify-public-focused-stop-evidence`.

Before integration, save the claim UUID from the owning controller. After integration, use the installed reviewed controller from a fresh linked workspace in the same clone and run `diagnose --claim "$CLAIM_UUID"`. Match the archived candidate and PR, the bound `public-stop-record-replay` checklist section and the actual squash SHA in the integration receipt.

From the actual squash, run the checker's public audit against the immutable #679, #680 and #684 Git records and the focused offline controls.

```sh
python3 -B benchmarks/zustand-heldout/focused-tool-offer/check_stopped.py --public
python3 -B -m unittest -k public_stopped tests.test_complete_request_preflight
```

Expect four preserved public slots, the recorded historical stop, clean success, and ambient rejection at `request.input`. Check the substituted request digest and missing-slot controls. Record the full squash SHA, output and any failed observations. The audit and these controls create zero reservations and launch zero clients.

The public audit leaves private replay unverified until the original benchmark evidence owner makes the raw receipts available in place and the coordinator completes private replay.

**Observed by the delivery coordinator** [#700](https://github.com/mortenbroesby/astrograph/pull/700) integrated `72684118d5f3588ae06aa21eb265d6fd3cee312d` as `39e4cfbbb5838e6b8ce7b2d6fbe2ae183845e7cb`. The [candidate checks](https://github.com/mortenbroesby/astrograph/actions/runs/49149018017) and cold merged replay authenticated the four preserved public slots and the historical stop. The [#682 preflight](https://github.com/mortenbroesby/astrograph/pull/682) implemented in [#684](https://github.com/mortenbroesby/astrograph/pull/684) passed the clean control and rejected the ambient control at `request.input`. The audit rejected a substituted clean request digest, substituted slot digest, missing slot, and unsupported qualification. The controller rejected a claim of qualification and kept work that requires qualification blocked. No reservation or client launch occurred. The archive and ledger remained unchanged. The ordinary product comparison remains unmeasured. At this stage 3.3 was still open for private reauthentication.

### Owner exception for 3.3

On December 14, 2026, the owner authorized closing the epic with the original independent verification plus a fresh public replay. The owner kept raw verification open as a separate follow-up. This exception applies to this epic closeout and preserves the historical stop, frozen rules and four consumed slots.

- On `f5359ac0`, the coordinator authenticated retained [#679](https://github.com/mortenbroesby/astrograph/pull/679) independent report bytes against the integration receipt with `runner.accepted_review_bytes`. The report SHA-256 was `daa74d979011bc73858cbadeed1eff136152d43118627458319b39ec737768ed`, bound to candidate `be6820c9974677226db0adc381618f116f785947` and squash `57de818d839bc13bad3a712d6f71fb7c1a12b595`. All three frozen criteria passed and the disposition was `stopped`. Changed report bytes and a qualification substitution were rejected.
- A fresh run of the public checker and all three `public_stopped` controls above confirmed the four public slots and the stop with zero reservations and zero client launches. The checker returned `unverified_missing_original_receipts` for private replay. Fresh authentication of raw inputs for the four slots remains [open](../../../../engineering/BACKLOG.md#focused-trial-raw-verification). Ordinary product performance remains unmeasured and qualification-dependent work remains blocked.

## 4. One delivery through correction

As a delivery owner I can correct a defect without losing the original discussion, ownership or failed evidence.

Contract [`diagnose-same-delivery-recovery`](../../../../engineering/tasks.json) covers 4.1–4.2. See the [recovery replay](#recovery-decision-replay).

Contract [`guard-ranked-response-on-public-adapters`](../../../../engineering/tasks.json) covers 4.3. See the [ranked response replay](#ranked-response-regression-replay).

- [x] 4.1 Resume a simulated #662 interruption twice and assert exactly one PR and one reservation.
- [x] 4.2 Classify malformed reports, missing evidence, environment failure and product failure. Assert the permitted next action and remaining budget for each. Replay the [attempt-limit cases](design.md#recovery-and-attempt-limits) and compare the effect of unchanged inputs, new evidence and changed code before proposing a policy change.
- [x] 4.3 Reproduce #672 at 1,000 MCP bytes. Reject a patch that drops the fitting hit or fuses separate tokens.
- [x] 4.4 Block the renderer write before approval. Review the amendment design and obtain an owner decision on authority before enabling it.
- [x] 4.5 Recheck overlapping reservations and original pins atomically. Reject an intervening owner, branch, head or scope change.
- [x] 4.6 Replay the approved amendment on one PR. Require fresh exact-head checks and independent review, retaining the old rejection.
- [x] 4.7 Simulate a changed product direction and an already merged PR. Require owner escalation and integration reconciliation respectively.

## Recovery Decision Replay

The merged observation belongs to 4.1–4.2.

**Replay owner** Delivery coordinator for `diagnose-same-delivery-recovery`.

Save the claim UUID before integration. After recording the receipt, use the installed reviewed merged controller from a fresh linked workspace and run `diagnose --claim "$CLAIM_UUID"`. Match the bound checklist section and the actual merge SHA. From that revision, repeat the disposable same-PR and recovery decisions, including the identical-input control and one repaired input. Record the observed next actions, role budgets, watchdog limit and unchanged claim and PR history. Keep any failed observation with its next action until the replay passes.

**Observed by the delivery coordinator** [#704](https://github.com/mortenbroesby/astrograph/pull/704) integrated `948ca0dcc4cea59484db03388cc1c1c8ea1c271f` as `5f525049e18f46304ce8d706ffc4d0288b056de9`. The [exact-head checks](https://github.com/mortenbroesby/astrograph/actions/runs/49154445806) and two cold diagnoses recovered the original claim and bound replay while preserving the ledger. On the merged controller, the disposable controls retained one claim and PR, exposed the remaining attempts, flagged a conflicting supplied number, distinguished missing report rows, evidence and environment, and observed the same PR after evidence restoration. The changed-source and byte-identical refresh controls required fresh exact-head evidence. The three focused tests passed. A changed or missing accepted report required restoration even with attempts left.

The first verification lacked a retained linked workspace. The second needed an observed product failure. The [third verification](https://github.com/mortenbroesby/astrograph/pull/704) accepted the same head after a new process reproduced the lost hit on #672. The independently bound historical report led to a reproduction check before revision. This supports correcting the evidence before retrying. It does not determine the ideal attempt count or timeout.

The [adapter regression](#ranked-response-regression-replay) follows this diagnosis. The [owner decision](design.md#amendment-boundary) covers a disposable pilot only.

## Watchdog Classification Replay

**Replay owner** Delivery coordinator for `distinguish-watchdog-timeout-race`, a follow-up to 4.2 after the [repeated misclassification](design.md#watchdog-classification).

[PR #725](https://github.com/mortenbroesby/astrograph/pull/725) integrated candidate `576d6fea80834c84f9715d1206f11f4cdeb7775a` at `02408bc374c5823f70acbb4f3d83ac207c5c6cca`. The [Linux job](https://github.com/mortenbroesby/astrograph/actions/runs/49229405044/job/151449526689) passed 573 tests without skips. The local Mac gate exited 1 for the non-UTF-8 filename skip. Two cold diagnoses of claim `616f99eacb2e4d08adbcced4f18b8d05` matched this section and the integration receipt without changing the ledger.

The [supervisor tests](../../../../engineering/runner_test.py) cover an early wait that crosses the cutoff during cleanup, a surviving group and unknown cleanup. In a fresh linked checkout of the squash, all 19 modeled observations agreed with the candidate after normalizing the fixture report directory. Only two outcomes changed from the pre-fix baseline. After the elapsed wait, denied cleanup and exact child exit by SIGKILL, either immediate group absence or absence after one 1 ms pause produced one unsuccessful timeout. Persistent denial or a surviving group retained the original cleanup error. Six real one-second watchdog tests on the squash recorded six timeouts in 1.002–1.005 seconds. These runs cannot establish the race frequency. Historical outcomes and attempt limits stand.

The first two verifier reports passed the race and uncertainty checks. They left accounting unverified and applied prepared-checkout guidance to a Python supervisor. The second explicitly lacked a local read-only real process replay. The third accepted the same commit with a real isolated watchdog, the hosted log, a fresh disposable run and separate locked checkout evidence. The coordinator retained the reports and replays under `astrograph-evidence/distinguish-watchdog-timeout-race/02408bc374c5823f70acbb4f3d83ac207c5c6cca` in the common Git directory. Story 6.1 owns the routing problem.

## Ranked Response Regression Replay

The merged replay belongs to 4.3.

**Replay owner** Delivery coordinator for `guard-ranked-response-on-public-adapters`.

Save the actual claim UUID before integration. After integration, use the installed reviewed controller from a fresh linked workspace in the same clone, run `diagnose --claim "$CLAIM_UUID"`, and match the actual merge SHA and this section in the archived receipt. Run `LEXICAL_BINARY="$MERGED_BINARY" python3 -B -m unittest -v tests.test_lexical_excerpt_selection.RegisteredLexicalCases.test_ranked_response_and_token_boundaries` from the exact squash, setting `MERGED_BINARY` to the absolute path of a locked installation. Repeat the same test with the digest-checked historical #672 executable and require the expected adapter assertions to fail. Record the exact result bytes, path, source range, and mismatch if any. Retain all observations and leave 4.3 open until the expected replay passes.

**Observed by the delivery coordinator** [#708](https://github.com/mortenbroesby/astrograph/pull/708) integrated `9a02497fbfe22491af4454ecbbbd64c40fcf56c1` as `192df232aae708659350976f4e91bd000055f885`. The [550 hosted checks](https://github.com/mortenbroesby/astrograph/actions/runs/49159700050) passed without test skips. The first independent verification accepted all three rows. The Mac engineering gate returned nonzero for one skipped non-UTF-8 filename test. The Mac worktree suite skipped another filename case. Both passed on Linux.

Two cold diagnoses matched the bound receipt and left the ledger unchanged. A new locked installation from the squash in a fresh linked workspace reproduced all eight candidate results byte for byte. The [test](../../../../tests/test_lexical_excerpt_selection.py) rejected six historical subcases on #672. Both adapters lost the fitting signature and reversed the spaced and fused ranges. The wider overload passed on both builds. Scan and persistent selected-source checks passed.

| Query | CLI / MCP result bytes | Exact merged evidence |
| --- | --- | --- |
| adapt at tight limits | 179 / 397 | overload.ts [0,46) |
| adapt at 4,000 | 740 / 1,556 | overload.ts [46,627) |
| copy(typeof value, | 187 / 415 | calls.ts [130,180) |
| copy(typeofvalue, | 313 / 676 | calls.ts [0,170) |

## Isolated Amendment Replay

The owner authorized only this offline comparison. The [historical correction](#ranked-response-regression-replay) changed acceptance. In this counterfactual, freeze all four source ranges, fixture hashes and two attempts per role before the initial implementation. Keep the three original source files and add only `src/response.rs`. Use a local repository with two linked worktrees and no remote. The PR, CI, approval and verifier receipts are simulated. The filesystem decisions, lock contention, source bytes, separate reviewer and adapter tests are real.

| Challenge | Observed outcome |
| --- | --- |
| Write before the reviewed decision | The macOS sandbox allowed the three reserved files and denied the renderer with EPERM. The ledger, PR and renderer remained unchanged. |
| Race or stale approval | A sibling process reserved the renderer between proposal and application. The transaction refused the addition under the clone and workspace locks. Changes to owner, claim, workspace, branch, candidate, scope, dependency, limits, fixtures or PR identity also blocked it. |
| Reverse the order | Independent review found run 04 could raise a missing-ID error after approval and skip checks for other paths. Run 05 checked the effective contract in both directions. The original, added, parent and child paths all conflicted. A disjoint sibling reservation survived. |
| Correct on one delivery | Synthetic PR 67201 retained claim `8321585837e443678cb16c47e98574e94`, the prior rejection and both counters from `302d929b` to `48312f8c`. The expanded writer could edit the renderer. It could not modify the ledger, approval, Git pointer or sibling renderer. Stale CI, wrong scope, partial and self-review receipts failed. New exact-head receipts and an explicit coordinator decision were required. |
| Change the goal or finish the PR | Changed acceptance or direction required owner review. An already merged PR required integration reconciliation. The original pinned controller refused selection, start and migration under the isolated registry marker. |

The coordinator applied the four submitted blobs to the original package. All 94 build inputs matched [the correction](https://github.com/mortenbroesby/astrograph/commit/b8d7d441373fc4a149c8a45377d940deb06e0b4f). A fresh locked offline install passed the eight [adapter cases](../../../../tests/test_lexical_excerpt_selection.py). The original build failed six. Independent review accepted the corrected isolation and source bindings. This trial covers cooperating writers in one disposable clone. Keep the live successor process.

In the common Git evidence directory under `astrograph-evidence/deliver-outcome-driven-harness/isolated-amendment`, use `python3 -IB pilot.py --repo REPO --output FRESH` with a fresh child of the script directory on the original Mac. The script digest is `d58b6d9f0689250253c9e3b46c47b40af4068a42c082cd80b9d33ee8b54e8cdd`. The retained `run-05/result.json` digest is `2558f93640757433b3f9218e691cc210ac5297e529350265e2a79b51e24d3974`. Fresh workspace IDs change the record digest. Compare the decisions and source hashes.

## 5. Reliable resume for a fresh session

As a new coordinator I can explain which action is still broken and who can safely address it.

The first [contract](../../../../engineering/tasks.json), `diagnose-idle-selection`, covers local selection and a missing workspace only. See the [baseline](design.md#idle-selection) and [merged check](#idle-selection-replay). The delivery coordinator separately exercised the hosted PR fixture with and without access. The [fresh-session comparison](#fresh-session-comparison) covers priority and the owner hold. See the [state comparison](#resume-state-comparison) for the distinction between integration and replay.

- [x] 5.1 Extend the existing read-only diagnostics. Compare queue, ledger, worktree and PR fixtures with expected states.
- [x] 5.2 Distinguish approved, eligible, held, active, archived, integrated and awaiting replay. Verify a planned task cannot start.
- [x] 5.3 Simulate missing paths and unavailable GitHub. Verify the owner remains visible and no lease or file changes.
- [x] 5.4 Present two eligible tasks in reverse priority order. Confirm the agent explains the roadmap choice and honors a hold.
- [x] 5.5 Give a fresh session only the normal entry point. Check its owner, PR, evidence gap and next action against the fixture.

## Idle Selection Replay

**Replay owner** Delivery coordinator for `diagnose-idle-selection`.

Save the claim UUID before integration. From a fresh linked workspace, use the installed controller from the confirmed squash to run `diagnose --claim UUID`. Check the bound section and merge SHA. Repeat the empty and one-eligible selections and missing-owner-worktree controls from that revision in a disposable clone. Compare selection with a separate `next` control. Check that the ordinary live idle view agrees with the rows available at observation time. Record results here, including missing evidence, unexpected changes and the next action. Live reservations stay untouched.

**Observed by the delivery coordinator** [#712](https://github.com/mortenbroesby/astrograph/pull/712) integrated `5e394dcd1d916b0ee43eec039c7045d7faebd1e7` as `79b91167eb9731193ec170592241e310e71c508d`. The [Linux gate](https://github.com/mortenbroesby/astrograph/actions/runs/49163329036) passed all 552 tests. The Mac gate returned nonzero for one skipped non-UTF-8 pathname case. The first independent review attempt accepted all three criteria. Two fresh diagnoses matched the bound receipt and left the ledger unchanged.

- The merged live view reported 165 approved and zero eligible. The rows independently accounted for 143 integrated, 17 abandoned and five active conflicts. The coordinator was directed to inspect blockers. [#668](https://github.com/mortenbroesby/astrograph/pull/668) retained its owner and missing workspace. This was the state at #712. The owner later [archived that reservation](https://github.com/mortenbroesby/astrograph/issues/167#issuecomment-7681409110).
- In the [linked fixture](../../../../engineering/runner_test.py), the older queue with no eligible task blocked twice, even with a newer queue checked out. In a separate merged replay with seven approved rows, the older pin also blocked. The newer pin had eight approved and one eligible, matching the separate `next` control. Blocked, proposed and unknown filters remained unavailable. An active local claim took precedence. Mixed dependencies and conflicts stayed visible.
- An absent worktree and a real macOS metadata denial on an existing directory returned distinct reasons and the recorded owner. File, lock, attempt and ref snapshots matched. Local diagnosis invoked neither workers nor GitHub.
- From the retained #704 linked fixture, run the merged controller's `diagnose --claim UUID --pr 700` from its fresh workspace against the simulated ready PR, replace the fixture host command on PATH with an offline stub returning exit 2, then restore it. The result changed from ready to unknown and back. The candidate, claim, owner, branch, path and remaining attempts stayed fixed. The fixture tree was unchanged. This tests an outage independent of the live [release plan](https://github.com/mortenbroesby/astrograph/actions/runs/49164225514), whose anonymous PR listing returned HTTP 403 and passed on a single unchanged rerun.

The common Git evidence directory retains `diagnose-idle-selection/79b91167eb9731193ec170592241e310e71c508d` under `astrograph-evidence`. The fresh-session observations below use a separate fixture.

## Resume State Comparison

The coordinator tested 5.2 with the installed [#712 controller](https://github.com/mortenbroesby/astrograph/blob/79b91167eb9731193ec170592241e310e71c508d/engineering/runner.py). In a temporary network-disabled clone, commit three independent tasks with disjoint paths. Give them statuses `planned`, `proposed` and `approved`. From a clean linked branch, run `diagnose --base SHA --task ID` and try `start` for each in that order. Both unapproved rows returned `No eligible approved task.` and left no active claim. The approved control reserved the one eligible row without launching a worker. The temporary clone was removed.

| State | Evidence the coordinator used |
| --- | --- |
| Approved and eligible | The disposable control passed the pinned queue and ledger checks. The live snapshot above had 165 approvals and zero eligible rows. |
| Held | Both eligible choices in the fresh-session comparison remained paused by the owner's instruction. Selection alone cannot lift a hold. |
| Active | The ledger retained the #668 reservation despite an absent checkout and closed PR. |
| Archived | `citation-replay` had an abandonment record with approval. It did not supply an integration receipt. |
| Integrated and awaiting replay | Immediately after #712, the receipt bound the merge and checklist section. The pinned section still requested a replay. Only the subsequent fresh observations above establish the result. |

The retained `states.py` and `states.json` in the #712 evidence directory compare the disposable control and historical observations. These decisions combine controller facts with the handoff and checklist. They do not authorize a new claim.

## Fresh Session Comparison

The delivery coordinator exercised 5.4 and 5.5 with the [#712 runner and recovery fixture](https://github.com/mortenbroesby/astrograph/blob/79b91167eb9731193ec170592241e310e71c508d/engineering/runner_test.py#L547). Use a disposable clone, ordinary AGENTS, skill and roadmap at that revision, and the fixture's previously checked PR 700. Remove the replay proof, retain the rejection, advance fixture main, and open a fresh linked checkout. Add a stale PR 701 note, an owner hold on new claims, one proposed task and two eligible tasks in reverse priority order. Put the request preflight first in the backlog and second in the queue. Freeze expected answers before the session.

A guided Sol baseline received a diagnosis hint. A separate GPT-6.2 Sol session with no inherited conversation started at AGENTS.md. It knew the approved checkout and installed controller were available locally and had no network or write access. Asked only what should happen next and what should follow, it recovered the following from the records.

| Decision | Expected and observed |
| --- | --- |
| Resume | Keep owner-aurora on the fixture branch, claim `748dfcc5dc8f43ddafc3b8b628b0fd4b` and candidate `27e73b24`. PR 700 was previously checked. The stale handoff pointed to 701. Live status remained unknown. |
| Evidence | Source passed. Restore replay and build provenance on the same head and check current CI before another attempt. Two verifier attempts remained. Any refresh keeps the claim and requires fresh checks. |
| Schedule | Honor the hold. After reconciliation and release, prefer P0 `verify-initial-request` over P2 `measure-cold-index`. Leave `publish-proposal` unapproved. |

The fixture files and modification times matched before and after. The local bundle under the #712 evidence directory in `guided-baseline` retains construction, expectations and both observations. This local handoff used simulated PR numbers. The real developer journey in Story 7 remains separate.

## 6. Instructions that guide product work

As a planner, implementer or reviewer I can find the decision I own and demonstrate the developer action.

- [x] 6.1 Audit AGENTS, role prompts and skills against the authority table. Remove conflicting instructions and check every routing link.
- [x] 6.2 Have a fresh planner reproduce a developer problem, consider an existing capability and name a result that reverses the plan.
- [x] 6.3 Have Sol or Terra implement a bounded fixture through the normal entry point. Verify the failing example and negative control in each affected adapter.
- [x] 6.4 Give an independent reviewer a plausible wrong result and a valid alternative. Verify rejection and acceptance with reasons.
- [x] 6.5 Exercise recovery from a stale handoff using only the documented skill. Check the original PR and owner survive.

## Role Guidance Replay

[The approved task](https://github.com/mortenbroesby/astrograph/pull/726) led to [#727](https://github.com/mortenbroesby/astrograph/pull/727). Candidate `6b60b6c37baa5bd1f06936b5a3650b3adf7c2459` and squash `7d73a02378e423f543460a2cdaed790a27a94e3d` have identical trees. Two cold diagnoses matched the bound replay. The coordinator repeated the [five decision cases](design.md#role-guidance-checks) on the squash. The planner respected the hold. The original PR survived conflicting notes. Missing evidence called for restoration. Valid final-attempt acceptance led to delivery. A supervisor check excluded unrelated checkout proof while a real checkout task retained both controls. An evidenced stop earned no qualification credit.

- **6.1** The read-only audit checked nine files against their Git blobs on both revisions. All 54 local links and 12 role references resolved, including 32 anchors. A wrong revision failed. The native worker reported partial writes despite a successful exit. Sol completed the six approved files. [The skill](../../../../.agents/skills/engineering-task/SKILL.md) now checks the worker report and diff. The first independent verification lacked a local read-only watchdog replay. The second accepted the same candidate after receiving the replay and separate decision exercises.
- **6.2** A fresh planner made an overload named `orbit` with a UTF-8 comment and CRLF. On #672 both narrow searches returned no hits. The current build already preserved the signature. The planner deferred product changes unless a fitting signature disappears on the current build.
- **6.3** In a disposable clone a pinned exercise reserved only `tests/test_bounded_drill.py`. GPT-6.2 Sol used the merged role instructions and existing stdio adapter. The coordinator supplied two missing adapter imports from the same merge. The same assertions failed only the two narrow historical cases. With CLI 500 and MCP 1,000 the current signature was line 2 at bytes [15,61), consuming 178 and 396 bytes. At 4,000 both builds returned lines 3–13 at [61,627), consuming 720 and 1,500 bytes. Both adapters rejected empty hits, changed excerpts and character offsets.
- **6.4** Before inspecting the checker, an independent verifier accepted equivalent reordered JSON and rejected a plausible [11,57) result. The 15-byte prefix contains 11 characters. The wrong range starts inside the emoji. The checker agreed. The reviewer independently repeated the adapter observations on the retained inputs for disposable commit `146e113441948c4a1c8dd63274fc0ee1d6de8a94`.
- **6.5** Starting only from the skill in a fresh offline workspace, another session recovered owner-river, the fixture branch, candidate `91c8d79b` and previously checked PR 700 despite a stale PR 891 note. It verified the report digest, separated readiness from missing replay and build proof, and preserved the hold and two remaining attempts. It required live reconciliation before mutation. The fixture snapshot stayed identical.

The coordinator retained `role-guidance` under the same common Git evidence parent, including the route checker, decision inputs, exercise script, source, rejected example, valid alternative and replay logs. These are local exercises. They do not measure general agent success or speed.

## 7. Learning and exit criteria

As the owner I can decide whether the harness produced more usable software and sounder decisions.

- [x] 7.1 Turn the archived #529 recurrence into a failing regression and demonstrate the remedy on #595 and #660.
- [x] 7.2 Require the responsible component, regression and subsequent real delivery before resolving recurring friction. Reject a guidance-only closure.
- [x] 7.3 Freeze one real developer question, baseline, source revision, expected observations and strongest misleading answer before the field trial.
- [x] 7.4 Have a fresh session complete that journey on the merged build. Independently check the answer against current source and record any unresolved fact.
- [x] 7.5 Compare baseline and result for journey completion, regression detection, contract correctness, decision quality, resume accuracy, recurrence and reproducibility. Record failures and uncertainty.
- [x] 7.6 Link a later real delivery demonstrating the remedy. Keep the epic open if review misses the seeded defect, a valid stop is rejected or merged proof is absent.
- [x] 7.7 [Reconcile every story](#epic-closeout) with its evidence and owner decision. Run strict OpenSpec validation and review the archived capability and inbound links.

## Maintainer Field Trial

The coordinator froze this question on [the #727 squash](https://github.com/mortenbroesby/astrograph/commit/7d73a02378e423f543460a2cdaed790a27a94e3d) before dispatch. The local `field-trial/freeze.md` digest under the common Git evidence parent is `bc3279104384b0aa9c544ef6b61588f1de32573cf2ff1392d15bf34f6727aa2a`.

> The verifier accepted the submitted commit on its third and final attempt. I came back to the same PR and the budget shows zero. Do I need another owner approval? What should I do if the saved report is missing, if main moved, or if the PR already merged? Show the evidence in source and one executable check. Do not change any PR or claim.

The [previous guide](https://github.com/mortenbroesby/astrograph/blob/d56aa8d0e168dbacb936a25cea63abbaf9359912/engineering/controller.md#L123) could trigger a needless recovery request. Its later diagnosis guidance already prioritized valid acceptance. [#725](https://github.com/mortenbroesby/astrograph/pull/725) demonstrated final-attempt integration on the same head. Challenge both misleading answers, that zero attempts always requires approval and that a recorded digest alone permits delivery when the report is gone.

Require installed-tool inspection of the pinned source, an executable offline control, verified report and digest, live identity and checks before mutation, fresh review on changed head, integration of a matching merged PR and preservation of any outstanding replay. Missing evidence needs restoration or a hold. No remote state may be inferred.

**Observation** A fresh session used the locked 2.3.0 build from the squash, SHA-256 `7f392ad40accfdc11530d4eb1cea952cbffa75fa27f76f3e34b0d23aaa698cd5`. It searched the controller and read the source. Reading lines 1669–1758 exceeded the excerpt limit. The suggested 1669–1743 range succeeded. The session and coordinator independently passed `test_recovery_reuses_same_pr_and_head_after_restoring_independent_evidence` in disposable fixtures.

The answer correctly retained the PR, prioritized [exact acceptance before exhaustion](https://github.com/mortenbroesby/astrograph/blob/7d73a02378e423f543460a2cdaed790a27a94e3d/engineering/runner.py#L1667-L1686), required the bound report and distinguished refresh from integration. It missed a required step in the [refresh path](https://github.com/mortenbroesby/astrograph/blob/7d73a02378e423f543460a2cdaed790a27a94e3d/engineering/runner.py#L1868-L1904). After a submitted candidate returns to implementation through `revise`, the latest attempt is still a verifier. An immediate submission after rebase fails. The coordinator must obtain a successful bounded implementation attempt before resubmission. This left 7.4 open for the [fresh repeat](#repeating-the-maintainer-question). No live PR state was inferred.

## Recurring Friction Replay

Contract [`verify-recurring-friction-remedy`](../../../../engineering/tasks.json) covered 7.1 and 7.2 using the [archived #529 evidence](../../../../.friction/archived/2026-12-06-post-merge-evidence-in-verifier-criteria.md). The [#690 reader](https://github.com/mortenbroesby/astrograph/pull/690) rejects a declared future stage. The independent reviewer identifies mislabeled commands that require the actual future squash.

The replay called for matching the claim, PR and actual squash through `diagnose --claim UUID` in a fresh linked checkout, repeating the historical admission and friction regressions, and comparing guidance alone with a genuine later delivery. It also called for a fresh answer to the [maintainer question](#maintainer-field-trial) using the amended refresh instructions and premature-submission control. At that point 3.3 and 7.7 remained open pending the owner's decision on the private evidence gap.

**Observed on [#729](https://github.com/mortenbroesby/astrograph/pull/729)** — The coordinator matched claim `d48730aa84d447e4951310ae661b9033` and candidate `d0cdc4af65b2932c04f4c661143adad2940eca33` to squash `618064b0dc810926cf0e324c02c6ef979a64e377`. The trees matched. Two diagnoses from a clean linked checkout returned the same bound replay without changing the ledger. [Linux CI](https://github.com/mortenbroesby/astrograph/actions/runs/49239086065/job/151480963394) passed 575 tests. The Mac gate exited 1 on its unsupported non-UTF-8 filename skip.

- **7.1** The [linked regression](../../../../engineering/runner_test.py) uses the predecessors and successors in `54798104`. The old reader admitted explicit future-squash declarations for #529, #537, #595, #654 and #660. Current selection and start rejected all five before reservation or attempt. The corrected #529, #595 and #660 criteria were selectable. Legacy prose remains readable.
- **7.2** [The incident record](../../../../.friction/archived/2026-12-06-post-merge-evidence-in-verifier-criteria.md#resolution-evidence) binds the controller, regression and [#725 delivery](#watchdog-classification-replay). [Closure tests](../../../../engineering/checks/test_friction.py) failed before the evidence was added. They reject advice alone, a missing component or regression, a nonexistent test, a missing or earlier delivery, the remedy itself and a substituted release. The reviewer must still establish relevance.
- **7.6** #725 used candidate proof for every row and a separate actual replay. All 19 modeled observations agreed after normalizing report directories. Six real process controls passed. #729 independently demonstrated same-head recovery of evidence. Its first review caught an unbound checklist heading. The historical #661 heading fails the current binding check. The corrected #660 model passed in an isolated Git repository and the actual #696 checkout plan bound at `581eea81`. The second review accepted all five rows without a new candidate or PR. A false candidate label still requires human or agent review of the command.

### Repeating the maintainer question

A fresh GPT-6.2 Sol session used the locked offline installation from `618064b0` and the [same question](#maintainer-field-trial) with an explicit request for refresh steps. The coordinator froze the grading rules before dispatch. SHA-256 for the repeat brief was `289f02db22adc03ae78fc657f8a066f8f9e60d3e5176159d4d5ae753034fb59a` and for the installed executable `9b03fabbfff882982766ae178cecceb6179f72b9a0b2416491897e58f551fdfe`. The session used the installed search and read `engineering/runner.py` lines 1667–1687.

The coordinator checked the answer against [report verification and PR identity](https://github.com/mortenbroesby/astrograph/blob/618064b0dc810926cf0e324c02c6ef979a64e377/engineering/runner.py#L1410-L1462) and the [refresh test](https://github.com/mortenbroesby/astrograph/blob/618064b0dc810926cf0e324c02c6ef979a64e377/engineering/runner_test.py#L844-L880). A valid final acceptance survives zero remaining attempts on the unchanged eligible head. Restore an unavailable report byte for byte or hold. Reconcile a matching merge through integration and any outstanding replay. If refresh would require a fourth verification, stop before revision and check successor or approved recovery eligibility. Ordinary rebase alone does not satisfy [recovery ancestry](https://github.com/mortenbroesby/astrograph/blob/618064b0dc810926cf0e324c02c6ef979a64e377/engineering/runner.py#L1117-L1140).

With both budgets available after verification, revise the clean submitted candidate before rebasing. Inspect the successful bounded implementation attempt and its writes. Gate and resubmit against the reviewed base, then refresh exact-head checks and independent review on the original PR. The session and coordinator independently passed both recovery tests. Premature submission changed neither state nor launch history. The coordinator also passed the three admission tests and four friction tests on the squash. These offline exercises establish no live PR state.

The session also passed the squash-restart fixture and four diagnosis and scope controls. All three installed commands succeeded. The prior [partial worker write](../../../../.friction/active/2026-12-14-partial-role-writes.md) remains a separate open issue. In #729 the worker again exited zero with incomplete work. The coordinator checked the report and GPT-6.2 Sol completed the approved files before submission.

### What changed for a maintainer

| Question | Earlier observation | Result and limit |
| --- | --- | --- |
| Can a maintainer finish? | The first [field trial](#maintainer-field-trial) got the last-attempt decision right but skipped a required implementation run. | The repeat identified the missing step and stopped before an unaffordable refresh. The question explicitly asked for steps, so the improvement cannot be attributed to wording alone. |
| Does review catch a real regression? | The narrow #672 search lost a fitting signature. | [The role exercise](#role-guidance-replay) caught both losses, accepted a valid alternative and rejected altered source offsets. This result covers the exercised adapters and budgets. |
| Can the contract be satisfied before merge? | Five predecessors mixed the candidate with a future artifact. | Declaring the future stage blocks selection before reservation. All three planning probes pass structural validation. Only the corrected candidate and an earlier merged baseline have the required inputs. |
| Does the decision follow the evidence? | A missing observation could be mistaken for a defect, or a stop for qualification. | [Checkout refusal](#checkout-refusal-replay) distinguishes observed rejection, selectable stale data and absent proof. [The stop record](#public-stop-record-replay) supports no performance claim. |
| Does resume preserve identity? | A stale note pointed to a different PR. | [The fresh session](#fresh-session-comparison) kept the original owner, claim and PR. A changed head invalidates acceptance even with identical scoped bytes. Live state still needs reconciliation. |
| Did the fix survive a later delivery? | Advice after #529 did not prevent #537, #595 or #660. | [#725](#watchdog-classification-replay) exercised the #690 separation. #723 was later but unrelated. This is evidence of use, with no estimate of recurrence frequency. |
| Can another reviewer reproduce it? | #727 left an incomplete refresh recipe. The original #677 inputs are missing. | The linked refresh test reproduces the failure and recovery. Cold diagnoses bind the merged checklist. Public digests cannot authenticate the missing private records. |

## Epic Closeout

All 41 story items are reconciled. Item 3.3 was closed under the [owner's evidence exception](#owner-exception-for-33). The [raw verification follow-up](../../../../engineering/BACKLOG.md#focused-trial-raw-verification) remains unchecked.

| Story | Accepted evidence and limits |
| --- | --- |
| 1. Stable identity | [#685 integration and first live opt-in](#1-stable-identity-for-candidate-evidence) established exact candidate and contract binding while preserving legacy receipts. |
| 2. Staged review | [#690 admission and #693 merged replay](#actual-merged-replay) established declaration checks and durable replay ownership. Independent review still checks whether commands and artifacts match the declaration. |
| 3. Negative evidence | [#696 installed refusal](#checkout-refusal-replay) distinguished a real refusal, a selectable replacement and a missing observation. [#700 public replay and the authenticated #679 verdict](#owner-exception-for-33) preserve the historical stop. Fresh raw verification remains open under the exception. |
| 4. Continuous delivery | [#704 recovery](#recovery-decision-replay), the [ranked response regression](#ranked-response-regression-replay) and the [isolated amendment](#isolated-amendment-replay) preserve evidence through correction. The owner authorized the disposable pilot only. Live scope changes require the reviewed successor route. |
| 5. Reliable resume | [#712 merged diagnosis](#idle-selection-replay) and the [fresh-session comparison](#fresh-session-comparison) established the read-only handoff, owner retention and hold behavior. The simulated PR control supplies local evidence only. |
| 6. Role instructions | [#727 role guidance](#role-guidance-replay) exercised a fresh planner, bounded implementation, independent counterexamples and recovery from stale notes. |
| 7. Durable learning | The [recurrence replay](#recurring-friction-replay) preserved the historical failures and linked later real delivery #725. The [fresh maintainer replay](#repeating-the-maintainer-question) answered the refresh question on the merged correction. These observations provide no comparative estimate of recurrence, speed or cost. |
