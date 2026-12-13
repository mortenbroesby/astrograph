---
name: engineering-task
description: Execute or independently verify one approved Astrograph contract.
---

1. Read the queue, pinned acceptance and current handoff. Record the full approved main SHA. Install the [trusted controller](../../../engineering/controller.md) from it.
2. Run `status` in the assigned worktree. Resume its claim or use `next --base SHA` and `start --base SHA`. Reconcile Git, controller and PR state before retrying interrupted work. Preserve live ownership.
3. Run the bounded native attempt. Check scope, commit, and `submit`. Record the candidate SHA, retries and friction. Keep guidance edits within scope, verify them and link the case in the PR. Use the [friction workflow](../../../.friction/README.md) for unresolved remedies.
4. Run `python3 -B engineering/gate.py --revision "$(git rev-parse HEAD)"` on a clean checkout. Use the base's `engineering/review_scope.py` to find protected changes. Have the independent verifier check source, tests and a negative case against the frozen criteria. Include changes to verification.
5. For a candidate ready to review, open the PR ready so the first exact-head CI run can qualify it. Use a draft for unfinished work or handoff. For an existing draft, mark it ready as soon as the candidate is reviewable and identify the new run by PR and exact head. Use the same reviewing and merging gates in either case. Record exact head, CI, outcomes and evidence gaps. Obtain [candidate review](../../../engineering/controller.md#review-the-exact-candidate) from the implementer in explicit review mode or a designated reviewer. Revise on failure and obtain fresh evidence for the new head.
6. For a same-scope refresh, rebase on reviewed main, rerun the gate, submit with `--integration-base SHA` and obtain fresh exact-head independent verification and candidate review. For exhausted verification, run `diagnose --pr NUMBER`. Follow a matching reviewed successor from the owning thread and worktree. If no approved successor covers the submitted claim, obtain the exact owner decision for recovery in the owning or coordinating chat. If direct relay hits an active writer, use the native session queue described in the controller guide. For a relayed decision, verify the original human reply as described in the controller guide. Use the [chat approval receipt](../../../engineering/controller.md#recover-or-archive-a-claim) from the owning workspace. Follow the [controller delivery sequence](../../../engineering/controller.md#coordinate-linked-worktrees). Update the backlog with the result and recheck eligibility. Keep consequential decisions with the owner.

Before claiming, match the observed developer problem to the roadmap, backlog and ledger. Reuse an existing contract or OpenSpec. Record the kind, benefit, priority, dependencies, scope and observable acceptance. For supporting work, identify the blocked journey or baseline. At review, show which action works, what remains, and what would reverse the conclusion. If the product criterion fails, record it and revise or defer.

For an experiment, write an acceptance criterion that the verifier can pass for either outcome. Require evidence that the measured thresholds justify adopting or deferring the candidate. Keep outcome-specific diagnostics in the evidence for that decision. The controller requires every frozen acceptance row to pass.

## Read-only evidence

- For Rust or retrieval use the skills linked from [AGENTS.md](../../../AGENTS.md). Read verifier guidance from the pinned base.
- Run the exact replay once under read-only conditions before submission. Prepare the contract's pinned inputs. If the verifier cannot build, pin hosted replay before claiming and include required CI wiring in scope.
- For mutable tests, prepare exact hosted CI metadata and log in the [controller evidence directory](../../../engineering/controller.md#prepare-review-evidence). Run `attempt --role verifier --pr NUMBER`.
- For range changes, replay a disposable coordinate-shifted binary and record the failing assertion. For grounded-answer changes, show the scorer rejects a plausible wrong citation. Build or cache evidence alone cannot prove grounding. Preserve supplemental evidence after temporary fixtures are gone.

For private benchmark captures, prepare a read-only replay before the first verifier attempt. Use the ignored evidence directory for permitted, credential-free requests, native traces, independent review chronology and sandbox probe results. For a staged experiment, retain both the initial publication and the exact-head results receipt before verification. Check the head, links and disposition in the second receipt. [Why both matter](../../../.friction/active/2026-11-29-verifier-local-evidence-inventory.md#staged-publication). Restrict access to the reviewer and owner. Check each published fingerprint against its private input. Exercise rejection without creating files and retain hosted proof for actual filesystem effects. [Why these checks matter](../../../.friction/archived/2026-12-13-incomplete-request-preflight.md)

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
