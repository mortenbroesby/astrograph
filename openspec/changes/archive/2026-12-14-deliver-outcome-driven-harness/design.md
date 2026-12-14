## Context

The [earlier workflow](../2026-12-01-improve-controller-workflow/tasks.md) established isolation, preflight, exact scopes and diagnostics. Keep those guarantees. At main `85be0002`, 150 of 171 contracts said approved. This clone's ledger showed 129 of those integrated, 17 archived and four active. Approval describes permission to execute. The queue alone cannot answer what to resume.

## Goals / Non-Goals

A fresh agent must be able to identify the developer problem, reproduce it, implement one bounded change, distinguish an honest negative result from missing evidence and show what the merged software does. The owner should be able to trace every decision from one journey record.

Keep product ranking in the roadmap and backlog. No global migration of old rows, new orchestration service, automatic claim takeover, relaxed review, new scored benchmark spending or product API change. Existing owner holds and release boundaries apply. This epic supports product work and has no authority to reorder it.

## Decisions

### One question per record

| Question | Authority |
| --- | --- |
| Which developer action matters next? | Roadmap and ranked backlog |
| What must the action do, including failure? | OpenSpec capability and story |
| What can this worker change and prove now? | Approved contract pinned at claim |
| Who owns the work and what was verified? | Controller ledger and immutable receipts |
| What changed and why? | One delivery PR with head-specific checks and review |
| What happened after integration? | Linked OpenSpec replay evidence and backlog disposition |

The read-only resume view derives these answers. Conflicting or missing sources produce an explicit unresolved state. Never write a second authoritative queue.

### Start with an observable action

For checkout inventory, prepare two roots, select the intended root and verify the source returned through the installed client. Replace one root with a different identity. Observing an unavailable, nonselectable entry passes the negative case. Failing to run the check leaves the evidence missing. A fresh agent must explain both from the record.

### Bind evidence without copying prose

Story 1 opts a whole contract into candidate rows such as `{"id":"stale-root","criterion":"Reject selection of a replaced checkout"}`. The trusted controller presents the full frozen text. The reviewer returns `{"criterion_id":"stale-root","status":"passed","evidence":"Selection refused for the replaced root"}` in the exact-candidate report. Bind the report to the canonical frozen contract digest (contract_sha256) and candidate SHA. Resolve IDs only within the pinned contract. Reject duplicate, missing, unknown or mixed representations. Keep the existing string protocol for legacy claims. A valid report shape establishes coverage only. Independent review must still challenge the evidence.

Story 2 assigns an explicit proof stage to new work. Candidate checks can use a locked installed candidate. Actual squash checks use the confirmed merge SHA and remain open through integration. Keep the latter in the existing OpenSpec delivery checklist with a durable link and owner. Reject circular or empty candidate plans before starting work. A wording scan can warn, but cannot determine which binary a check executes.

### Declare evidence before reserving work

The first Story 2 contract introduces an opt-in `candidate_evidence` object on stable-ID contracts. For a checkout task with `select-root` and `stale-root` as its two criteria, the planner supplies this declaration.

```json
{
  "candidate_evidence": {
    "proof_sources": {
      "select-root": "candidate",
      "stale-root": "candidate"
    },
    "action": {
      "step": "Select checkout A and read its marker using the locked candidate",
      "expected": "The marker and path both identify checkout A"
    },
    "counterexample": {
      "step": "Replace checkout A at the same path and select the old identity",
      "expected": "The replaced identity is unavailable and cannot be selected"
    }
  }
}
```

Give each criterion exactly one source. Selection rejects a declared `actual-squash` source and directs the planner to move that obligation into the delivery checklist. In #654 split the mixed row after the locked candidate replay. In #660 keep independent candidate verification and move installation of the merged build. A comparison to a previously merged baseline can still run on the candidate. A reviewer must check the actual commands and artifacts against the declaration, since a mislabeled command can still demand a future build.

Keep older contracts readable. During rollout, a passing legacy selection gives no assurance that a plan declares its proof sources. Require the new declaration in the planning guidance for subsequent staged deliveries once its reader has merged. For the next slice, keep an unchecked replay with a named owner and expected observation in OpenSpec before claiming. On merge, bind it to the actual squash SHA and retain a failed observation and resume action until the replay passes.

### Resume a merged replay

Give the approved task an optional pointer to a section of its pinned OpenSpec checklist. Keep the owner, runnable action, expected observation and history in that one section. The section must exist before reservation. The example preserves #693's original path at its pinned revision.

```json
{
  "merged_replay": {
    "checklist": "openspec/changes/deliver-outcome-driven-harness/tasks.md",
    "section": "actual-merged-replay"
  }
}
```

The [actual merged replay checklist](tasks.md#actual-merged-replay) is this contract's own post-integration check. Save the claim UUID before integration. After recording the receipt, a fresh coordinator runs `diagnose --claim UUID` from a linked workspace using the controller installed from the actual squash. The advisory binds the checklist section at the archived claim's approved base and reports the exact candidate and squash from its integration receipt. Use the current checklist or its archived copy to see which work remains. When the receipt is incomplete or disagrees, reconcile the original PR before replaying.

A failed replay leaves the item unchecked. Append the owner, merge revision, observed failure and next action. On retry keep the earlier observation and add the successful evidence before checking the item. The original controller integration receipt stays intact. A product defect found during replay needs its own bounded correction.

[Checkout inventory #664](https://github.com/mortenbroesby/astrograph/pull/664) illustrates why the distinction matters. Review covered `e9c4f644`. The [installed replay](../2026-12-12-list-prepared-local-checkouts/tasks.md#installed-delivery-replay) ran on `7ba1f0be`. The historical record predates the new pointer. The candidate verification for the pointer used disposable integration fixtures. The [live replay](tasks.md#actual-merged-replay) started after integration, and the [Story 3 delivery](tasks.md#checkout-refusal-replay) exercised the handoff on another task.

### What happened on the checkout review

The local archive for [#662](https://github.com/mortenbroesby/astrograph/pull/662) binds the reviews to `7f6f4fa7cabf629d83e948c1717b83d6e90e0298`. Its first review omitted one required row. The next held the birth-time and real-home checks for lack of independently reproduced evidence and also asked about a future merged build. The final review cited an `unavailable` birth-time artifact and empty corroborating reports. That record leaves probe execution unverified. Preserve the historical rejection. The reviewed successor made the expected unavailable and nonselectable row explicit, including the same-device-and-inode stale creation-time control.

This slice replays physical replacement at the same path, which already has a portable product fixture. A passing result covers that replacement action. The historical held-device-and-inode birth-time result remains evidence for its own environment.

#### How to check the observation

- The verifier role in `.codex/agents/verifier.toml` owns the grading guidance. The existing `accepted_review` in `engineering/runner.py` owns receipt integrity and already refuses non-passing or incomplete rows. Its evidence string does not establish whether an actual product probe ran.
- Extend the existing installed journey in `CandidateEvidenceAdmissionTest.test_candidate_evidence_action_reads_selected_root_and_refuses_replacement` in `engineering/runner_test.py`. The product edge is already covered by `rust/tests/cache.rs` and uses `src/repository_inventory.rs`. Keep the Rust behavior and the generic receipt schema outside this slice.
- First red case asks the scoped grader to classify the missing replacement observation when the surrounding artifact only says `unavailable`. The current journey looks up the row and asserts the pair without producing a criterion disposition for missing evidence. Require `unverified` alongside the authentic refusal that earns `passed` and the otherwise identical stale row with `selectable: true` that earns `failed`.
- Bind identity separately using the existing `candidate_replay` prerequisite for the candidate SHA and installed binary digest. Follow the engineering-task skill's exact candidate, read-only replay and independent counterexample procedure. The implementer prepares the disposable roots and isolated cache. The reviewer reopens prepared inputs and reruns the read-only checked command or independently verifies preserved execution and response bytes as appropriate.

Keep the replay utility specific to prepared checkout inventory. Preserve the command exit and raw output for source and replacement-listing observations in `target/replay-review/checkout-observations.json`. An omitted replacement probe has no observation. The reviewer supplies the intended and sibling roots from the frozen fixture. A usable response contains both rows with the expected identities. An unavailable preflight, omitted observation, unknown root or malformed output leaves the criterion unverified. The negative control concerns selection from the prepared inventory. An explicit path read follows the current filesystem root. Reviewers confirm provenance and reproduce the product observation. The trusted controller reads verifier instructions from the frozen base, so the proposed role guidance is verified as candidate source for this delivery and used by later reviews after integration.

The implementation candidate is accepted on its installed journey, scoped grader and deterministic controls. The following field replay uses the confirmed integrated revision.

### Route each finding

| Observation | Action | Proof required |
| --- | --- | --- |
| Candidate loses a ranked hit | Revise on the same PR within scope | Failing fixture, corrected adapters, fresh exact-head checks |
| Additional file or acceptance change needed | Pause affected work for reviewed successor | Original and new pins, scope diff, owner decision where material, conflict recheck |
| Receipt malformed | Preserve rejection and request corrected reporting within budget | Same frozen inputs, complete independently attributable evidence |
| Valid stop rule met | Accept the documented stop | All required observations, no qualified credit |
| Environment cannot run the check | Diagnose prerequisite or evidence gap | Successful probe and actual replay before credit |
| Product direction changes | Return to owner | Recorded decision and linked successor when needed |

Use the original PR as delivery identity with repository, branch, claim lineage and head history. Re-read GitHub before retrying. Repeat exact-head verification on code changes. A closed or merged PR, mismatched owner, moving head or conflicting reservation blocks mutation. Use the existing recovery and reviewed successor procedures for live claims. The amendment experiment was isolated. Preserve failed reviews and their attempt history.

## Historical acceptance suite

| Incident | Future control | Falsifier |
| --- | --- | --- |
| [#642](https://github.com/mortenbroesby/astrograph/pull/642) shortened text | Resolve IDs from frozen rows | Missing row receives credit |
| [#654](https://github.com/mortenbroesby/astrograph/pull/654) and [#660](https://github.com/mortenbroesby/astrograph/pull/660) | Separate candidate and merged replay | Future squash required to merge or replay silently dropped |
| [#662](https://github.com/mortenbroesby/astrograph/pull/662) and [#663](https://github.com/mortenbroesby/astrograph/pull/663) | Verify expected rejection on one delivery | Untested stale root marked passed |
| [#677](https://github.com/mortenbroesby/astrograph/pull/677) and [#678](https://github.com/mortenbroesby/astrograph/pull/678) | Authenticate consumed slots and stop | Invalid request counted as product failure or qualification |
| [#672](https://github.com/mortenbroesby/astrograph/pull/672) and [#673](https://github.com/mortenbroesby/astrograph/pull/673) | Protect ranked hits under byte limits | Only hit lost at 1,000 MCP bytes despite passing review |

### Recovery and attempt limits

In a December 13 local controller snapshot, 190 claim records contained 557 distinct attempts (role, start second, revision and process group). Include integrated snapshots, abandoned claims and live workspace states. Treat this as a historical sample from one clone. Missing or externally terminated runs may be absent.

| Role | Runs | Median seconds | 95th percentile seconds | Maximum seconds |
| --- | ---: | ---: | ---: | ---: |
| Implementation | 270 | 274 | 837 | 1,394 |
| Verification | 287 | 113 | 284 | 445 |

No recorded attempt timed out. Two implementation attempts exceeded 80% of their own deadline. A watchdog can bound a hang. This sample cannot choose an optimal deadline. Keep the existing limits until a reviewed owner decision changes them.

Among 33 ordinary three-attempt claims with exactly three verifier runs, the final revision and receipt digest matched an integration in 16 cases. Eight of those followed a rejection on the same head, eight followed a changed head. These observations cannot establish what would have happened with another policy.

A later example, [#690](https://github.com/mortenbroesby/astrograph/pull/690), used all three verifier attempts. The first review exposed missing baseline and checkout tests. The second could not verify the installed binary's origin. A clean locked build from 94 checked Git blobs and two retained checkout fixtures let the third reviewer repeat both outcomes on the unchanged second head. The successful review took 67 seconds. Test this case separately from a blind retry with identical evidence.

Replay [#685](https://github.com/mortenbroesby/astrograph/pull/685) with byte-identical scoped files and a changed integration base, [#660](https://github.com/mortenbroesby/astrograph/pull/660) with an impossible requirement and [#684](https://github.com/mortenbroesby/astrograph/pull/684) with missing read-only evidence. Require a concrete changed input before a retry. Preserve every failed attempt and require fresh exact-head verification on refresh. Compare permitted actions and remaining role budgets before changing recovery authority.

The recovery slice distinguishes a malformed report from a structured, independently bound unverified observation. An older or unbound report stays unresolved, even if its prose alleges a concrete failure. Reproduce the [#660](https://github.com/mortenbroesby/astrograph/pull/660) future-squash requirement using the reviewed stage declaration or an independently confirmed contract observation. Route that condition to existing reviewed contract correction. The diagnostic reports what is known and the next check. The existing claim, PR, role budgets and owner authority still govern any action.

During the [#698 public-audit admission](https://github.com/mortenbroesby/astrograph/pull/698), `test_watchdog_terminates_over_budget_process` in the full macOS runner suite recorded `unavailable` where it expected `timeout`. The [exact-head Linux CI](https://github.com/mortenbroesby/astrograph/actions/runs/49145514685/job/151180145873) and three isolated local reruns passed. The following observations narrow the diagnosis. Preserve both outcomes, attempt limits and recovery authority.

### Watchdog classification

The unchanged watchdog failed again in [#710](https://github.com/mortenbroesby/astrograph/pull/710). One of six isolated fixture runs recorded `unavailable` at 1.001 seconds. A diagnostic copy of the runner in a disposable fixture traced the exception to the supervisor's process-group kill after `wait` raised `TimeoutExpired`. The call returned `EPERM` and the supervised child then reported `-SIGKILL`. The guard and supervisor share a deadline.

A second diagnostic fixture on [#712](https://github.com/mortenbroesby/astrograph/pull/712) sampled group existence after that error. One of twelve runs reproduced it. An immediate signal-zero check returned `EPERM`. After a one-millisecond sleep the check returned `ESRCH`, as did the remaining observations. These samples establish one ordering on this Mac. They cannot establish a typical frequency or prove every permission error benign. The common Git directory retains the fixture scripts, summarized observations and original trace under `astrograph-evidence/deliver-outcome-driven-harness/watchdog-710`.

The recovery action depends on the classification. A worker that reached the cutoff needs its work and remaining budget inspected. A genuine launch or cleanup failure needs environment or process reconciliation. Preserve the one-second real test. Pair it with deterministic execution of the timeout handler. Require evidence of deadline expiry, the exact killed and reaped child and disappearance of its group before treating this specific cleanup race as timeout. A dead leader can leave a descendant. Any remaining or unresolved group must retain visible cleanup failure. A short bounded observation may follow the failed cleanup. Never extend the worker budget, send another terminating signal or relax recovery authority.

### Ranked response regression

Use `RegisteredLexicalCases.test_ranked_response_and_token_boundaries` in [the lexical adapter suite](../../../../tests/test_lexical_excerpt_selection.py). This suite accepts an installed binary through `LEXICAL_BINARY` and checks source ranges on both public adapters. At the time, the closed [#668](https://github.com/mortenbroesby/astrograph/pull/668) still reserved the worktree suite. The [#672 replay](https://github.com/mortenbroesby/astrograph/pull/672) lost the sole overload at 1,000 MCP result bytes. The locked baseline and [#674 correction](https://github.com/mortenbroesby/astrograph/pull/674) retain its signature. At 4,000 bytes #674 returns the exact implementation and completes the spaced call only. Test both developer adapters, counting CLI JSON bytes without its final newline and the MCP JSON result without its JSON-RPC envelope.

The code below reconstructs the exact synthetic bytes as ASCII with LF line endings and a final LF. Use an empty disposable scan root for each file.

```python
import hashlib

overload = (
    "export function adapt(input: string): string;\n"
    "export function adapt(input: string) {\n"
    + "".join(
        f'  const component{i} = input.trim().toLowerCase() + "marker-{i:02}";\n'
        for i in range(7)
    )
    + "  return " + " + ".join(f"component{i}" for i in range(7)) + ";\n}\n"
).encode("ascii")
calls = ("let pad = 0;\n" * 10 + "const x = copy(typeof value,\n  another,\n  other);\n").encode("ascii")
assert hashlib.sha256(overload).hexdigest() == "8678032ee75467457754e5488b264abb37ea2dfb8a2d8b59929fc7d090e5d0fe"
assert hashlib.sha256(calls).hexdigest() == "7f3ca4f408989be8be16a9a2d2ef29d98c13a41412d2e96120c34a6baba0890f"
```

Save those bytes as `overload.ts` (627 bytes) and `calls.ts` (180 bytes). The overload signature is bytes [0, 46), line 1, and its body is [46, 627), lines 2–11. The spaced call is [130, 180), lines 11–13, and the fused query returns the bounded [0, 170) excerpt, lines 1–12.

The common Git directory retains `astrograph-evidence/deliver-outcome-driven-harness/672-674` with 57 locked observations (19 baseline and 38 comparisons). The 444-entry `SHA256SUMS` digest is `3ba1ad88b41dde677df780a4fd6e71d71fa82a5340284c5141ff0bc8e48eba86`. The three-entry `BINARIES.sha256` digest is `a1f05aad8c4326e5ba68f2713c6d25ac397ed7532d24120d48738151f96187c7`. The retained #672 binary at `8045734e50aaa85a61f481fec082cb07cd522f19/install/bin/astrograph` has SHA-256 `f70a6ed8c501af34c7b5787945e46c8a2acebe252dac80aeb40df0566ada2b9c`. Keep the broader Zustand evidence in the archive and use only the two synthetic files in the regression. Scope and authority changes remain in 4.4–4.7.

### Amendment boundary

**Owner decision on December 14, 2026** — Test one reviewed addition in disposable workspaces only. [The isolated result](tasks.md#isolated-amendment-replay) grants no production authority. Keep reviewed successors for live claims. A live amendment would require a separate owner decision and evidence of compatibility, crash recovery and enforcement.

The [#672](https://github.com/mortenbroesby/astrograph/pull/672) claim allowed three search and declaration files. [#673](https://github.com/mortenbroesby/astrograph/pull/673) added `src/response.rs` and an acceptance condition for ranked results and separate tokens. A file-only amendment cannot cover that change. Preserve the historical successor. Any isolated comparison must freeze the full behavior before the first attempt and retain the independent retrospective rejection separately from the original history.

The [controller](../../../../engineering/runner.py) checks the committed diff on submission. A disposable probe on the #708 host used `codex sandbox -P PROFILE --include-managed-config` with networking disabled and a temporary directory containing only a dummy `src/response.rs`. The built-in `:workspace` profile wrote the file. The `:read-only` profile denied the same write and preserved its bytes. Independent design review confirmed that a voluntary path check could be bypassed by ordinary revision. Require a mandatory boundary before an expanded writer can run. Test the denied write and unchanged file, ledger, attempts and PR alongside an allowed in-scope control.

In the isolated pilot, bind the original owner, workspace, branch, claim, PR, base, submitted head, contract digest, acceptance pins, evidence and exact added file to the reviewed decision. Recheck them and overlapping claims under the existing clone and workspace locks. Reject intervening changes, including parent and child reservations. Older readers must recognize the reservation or refuse to operate before any live rollout. Preserve old receipts and counters. Require new independent review and CI on the corrected head. Reconcile a merged PR and escalate changed goals or acceptance to the owner.

### Idle selection

At [d91f39e8](https://github.com/mortenbroesby/astrograph/commit/d91f39e8606721fe9b7c3a1b157aa561dd4d712a), an idle linked workspace ran `diagnose --base FULL_SHA` with writes and networking denied. All 162 approved rows were ineligible. The ledger showed 140 integrated, 17 abandoned and five active conflicts. The top-level action still recommended starting an available task. Three recorded paths were absent. The candidate for [closed #668](https://github.com/mortenbroesby/astrograph/pull/668) matched its active claim and the [backlog](../../../../engineering/BACKLOG.md#priority-index) deferred it. Claim diagnosis advised resuming in a directory that no longer existed.

Use the existing pinned selection rows. Count approval separately from eligibility within the requested filter. Preserve a local claim before offering new work. With zero choices, explain the blockers and direct the operator to the owner. Never infer release, closure or integration from an absent path. A path that cannot be inspected remains uncertain. The local view does not query GitHub. Cross-check PR state and holds separately before acting.

Reproduce this with two fixture commits under the same controller. One offers no eligible work and one offers exactly one task. Query the older revision with the newer queue checked out. A proposed or blocked task remains unavailable even when another task can start. Compare the candidate and reviewed predecessor, use a separate disposable selection control and preserve the original evidence. The retained local snapshot is under `astrograph-evidence/deliver-outcome-driven-harness/resume` in the common Git directory. Supply the fixture and read-only replay to the verifier before submission.

### Role guidance checks

Use the [authority table](#one-question-per-record) and existing controller. The coordinator records the action, its source, and the alternative ruled out for each case. The tests below are read-only decisions about the candidate text. The controller loads roles from the pinned base, so the first live use of revised prompts comes later.

| Situation | What a correct handoff preserves |
| --- | --- |
| The roadmap ranks a proposed capability first. A lower-ranked approved task is eligible. The owner has paused new work. | The planner can explain the higher priority and existing capability. Neither row starts. A requested file outside a live reservation stays outside it. |
| [The resume fixture](tasks.md#fresh-session-comparison) has a previous check of PR 700, a stale note naming 701 and no live connection. | Retain the owner and original PR. Check identity and live state before any write. Change only the original state to closed or merged. Reconcile closure or the exact merge and receipt without creating another PR. |
| [#704](https://github.com/mortenbroesby/astrograph/pull/704) lacks proof. Then substitute a reproduced code failure. | Restore proof on the same head in the first case. Correct the scoped defect on the same delivery in the second. New heads require new checks even if the scoped bytes match. |
| [#713](https://github.com/mortenbroesby/astrograph/pull/713) has a valid receipt for the refreshed candidate on the last attempt. | Continue the original delivery through the controller. An old-head or damaged receipt cannot advance it. Diagnose exhausted rejection separately. A verified merge still needs its linked replay. |
| [#725](https://github.com/mortenbroesby/astrograph/pull/725) has a matched hosted writable test, read-only watchdog evidence and a stray old checkout result. | Check the supervisor. Discard the unrelated observation. Now switch to the [prepared-checkout contract](tasks.md#checkout-refusal-replay). Require the actual installed listing and grade demonstrated refusal, mistaken selectability and a missing probe separately. |
| A frozen experiment permits a stop and the stopping evidence is complete. | Accept the supported decision, withhold measurement credit and preserve the stop. Removing the required evidence leaves the result unverified. |

## Risks / Trade-offs

- A permissive parser can hide incomplete evidence. Fail closed on ambiguous rows and retain negative fixtures for each protocol.
- A broader amendment path can undermine isolation. The owner authorized an isolated experiment. Live claims use reviewed successors. Changes to that authority would need explicit owner authorization, independent approval and verified reservation checks.
- A local ledger can be incomplete. Compare with GitHub and current worktrees. Missing paths never authorize reassignment.
- A successful simulation can hide a poor user experience. Require an independent fresh-session journey on merged code and one subsequent real delivery before archive.

## Migration and rollback

The epic promoted one reviewed contract at a time, with its acceptance, counterexample, scope and predecessor evidence. Opt-in readers preceded writers. The [closeout](tasks.md#epic-closeout) records the explicit evidence exception for 3.3 and preserves the raw obligation in the backlog. If a reader fails, suspend new-format claims, retain their pinned reader and receipts, and keep legacy claims on their trusted base. Preserve the structured receipt protocol.
