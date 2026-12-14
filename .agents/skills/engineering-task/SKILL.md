---
name: engineering-task
description: Execute or independently verify one approved Astrograph contract.
---

1. Use the [delivery records](../../../engineering/controller.md#delivery-records). Read the pinned acceptance, linked evidence and relevant friction. The coordinator records the full approved main SHA and installs the [trusted controller](../../../engineering/controller.md) from it. Follow the [controller sequence](../../../engineering/controller.md#coordinate-linked-worktrees) for claim, submission and integration.
2. Before retrying, [diagnose the existing delivery](../../../engineering/controller.md#diagnose-a-blocker) from the owning worktree. Follow the controller routes for [refresh](../../../engineering/controller.md#migrate-or-refresh) and [recovery](../../../engineering/controller.md#recover-or-archive-a-claim), including the original human reply, approval receipt and native session queue when applicable. Keep consequential decisions with the owner.
3. Check scope and run the bounded native attempt. Before committing and submitting, compare the worker report and scoped diff to the expected writes, even after a successful exit. Resolve partial writes within the reservation and keep the original reports intact. Record the candidate SHA, retries and friction. Keep guidance edits within scope, verify them and link the case in the PR. Use the [friction workflow](../../../.friction/README.md) for unresolved remedies.
4. Run `python3 -B engineering/gate.py --revision "$(git rev-parse HEAD)"` on a clean checkout. Use the base's `engineering/review_scope.py` to find protected changes. Have the independent verifier check source, tests and a negative case against the frozen criteria, including changes to verification.
5. Update the confirmed open delivery PR. Open a PR only after confirming the delivery has none. Open it ready for a reviewable candidate or as a draft for unfinished work or handoff. Mark an existing draft ready once the candidate is reviewable and identify the new run by PR and exact head. Apply the same review and merge gates. Record head, CI, outcomes and gaps and obtain [candidate review](../../../engineering/controller.md#review-the-exact-candidate). After integration, record the result in the backlog, preserve any [outstanding merged replay](../../../engineering/controller.md#replay-after-integration) and recheck eligibility.

Before claiming, match the observed developer problem to the roadmap, backlog and ledger. Reuse an existing contract or OpenSpec. Record the kind, benefit, priority, dependencies, scope and observable acceptance. For supporting work, identify the blocked journey or baseline. At review, show which action works, what remains, and what would reverse the conclusion. If the product criterion fails, record it and revise or defer.

For new staged work, freeze stable acceptance IDs and declare each proof source in [`candidate_evidence`](../../../openspec/changes/archive/2026-12-14-deliver-outcome-driven-harness/design.md#declare-evidence-before-reserving-work). Before claiming, have an independent reviewer trace the proposed commands to their exact inputs and check which artifacts will exist before integration. A locked candidate and a previously merged baseline can both be available then. If a command requires the future actual squash, move that obligation to a separate, owned [`merged_replay`](../../../engineering/controller.md#replay-after-integration) in the pinned OpenSpec checklist. Selection checks the declared stage. The reviewer checks that the command and artifacts match it.

For an experiment, write an acceptance criterion that the verifier can pass for either outcome. Require evidence that the measured thresholds justify adopting or deferring the candidate. Keep outcome-specific diagnostics in the evidence for that decision. The controller requires every frozen acceptance row to pass.

## Read-only evidence

- For Rust or retrieval use the skills linked from [AGENTS.md](../../../AGENTS.md). Read verifier guidance from the pinned base.
- Run the exact replay once under read-only conditions before submission. Prepare the contract's pinned inputs. If the verifier cannot build, pin hosted replay before claiming and include required CI wiring in scope.
- For tests that need writable state, prepare exact hosted CI metadata and the verified job log as described in [Prepare review evidence](../../../engineering/controller.md#prepare-review-evidence). Retain the relevant read-only probes. Run `attempt --role verifier --pr NUMBER` through the controller.
- For range changes, replay a disposable coordinate-shifted binary and record the failing assertion. For grounded-answer changes, show the scorer rejects a plausible wrong citation. Build or cache evidence alone cannot prove grounding. Preserve supplemental evidence after temporary fixtures are gone.

For private benchmark captures, prepare a read-only replay before the first verifier attempt. Use the ignored evidence directory for permitted, credential-free requests, native traces, independent review chronology and sandbox probe results. For a staged experiment, retain both the initial publication and the exact-head results receipt before verification. Check the head, links and disposition in the second receipt. [Why both matter](../../../.friction/active/2026-11-29-verifier-local-evidence-inventory.md#staged-publication). Restrict access to the reviewer and owner. Check each published fingerprint against its private input. Exercise rejection without creating files and retain hosted proof for actual filesystem effects. [Why these checks matter](../../../.friction/archived/2026-12-13-incomplete-request-preflight.md)

### Prepared-checkout replacement

Use this replay when a frozen criterion requires prepared-checkout replacement. Confirm the exact installed candidate and reopen the labeled source from the intended root. Repeat the inventory listing in a fresh read-only process using the retained replacement fixture. Check the fixture paths independently and use [the replay utility](../../../engineering/replay_prepared_checkout.py) with the verified capture. Retain the source observation and installed listing.

Pass refusal only when a successful listing identifies the expected replaced root as unavailable and nonselectable and the control sibling as selectable. A usable listing that shows the replaced root selectable fails. An absent, unsuccessful or unusable listing leaves the criterion unverified. Grade the selectable-flag and omitted-probe controls separately from the real execution.

## Publication receipt

Pin `publication_issue` in the reviewed contract. Use a comment from that issue and set `comment_id` from its URL. The controller checks the ignored receipt against GitHub before charging verification.

```sh
mkdir -p target/replay-review
gh api repos/mortenbroesby/astrograph/issues/comments/"${comment_id:?set the publication comment ID}" |
  python3 -c 'import hashlib,json,sys
raw=json.load(sys.stdin)
comment={k:raw[k] for k in ("id","html_url","issue_url","body","updated_at")}
canonical=json.dumps(comment,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
print(json.dumps({"comment":comment,"sha256":hashlib.sha256(canonical).hexdigest()}))' \
  > target/replay-review/publication.json
```

Run `attempt --role verifier --pr NUMBER`. Recheck changed publication text before regenerating its receipt. CI-only review needs no publication file.
