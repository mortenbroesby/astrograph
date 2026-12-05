---
name: engineering-task
description: Execute or independently verify one approved Astrograph contract.
---

1. Read the queue, pinned acceptance and current handoff. Record the full approved main SHA. Install the [trusted controller](../../../engineering/controller.md) from it.
2. Run `status` in the assigned worktree. Resume its claim or use `next --base SHA` and `start --base SHA`. Reconcile Git, controller and PR state before retrying interrupted work. Preserve live ownership.
3. Run the bounded native attempt. Check scope, commit, and `submit`. Record the candidate SHA, retries and friction. Keep guidance edits within scope, verify them and link the case in the PR. Use the [friction workflow](../../../.friction/README.md) for unresolved remedies.
4. Run `python3 -B engineering/gate.py --revision "$(git rev-parse HEAD)"` on a clean checkout. Use the base's `engineering/review_scope.py` to find protected changes. Have a separate read-only reviewer check source, tests and a negative case against the frozen criteria. Include changes to verification.
5. Open a draft PR. Record exact head, CI, outcomes and evidence gaps. Revise on failure and obtain fresh evidence for the new head.
6. For exhausted review recovery, obtain the exact owner decision in the owning or coordinating chat. If direct relay hits an active writer, use the native session queue described in the controller guide. For a relayed decision, verify the original human reply as described in the controller guide. Use the [chat approval receipt](../../../engineering/controller.md#recover-or-archive-a-claim) from the owning workspace. Follow the [controller delivery sequence](../../../engineering/controller.md#coordinate-linked-worktrees). Update the backlog with the result and recheck eligibility. Keep consequential decisions with the owner.

Before claiming, match the observed developer problem to the roadmap, backlog and ledger. Reuse an existing contract or OpenSpec. Record the kind, benefit, priority, dependencies, scope and observable acceptance. For supporting work, identify the blocked journey or baseline. At review, show which action works, what remains, and what would reverse the conclusion. If the product criterion fails, record it and revise or defer.

For an experiment with a conditional fallback, write one acceptance statement that checks the decision in either outcome. For example, “Verify that the measured results justify adopting or deferring the candidate, and record the next gap.” The controller requires a pass on every acceptance statement. A separate failure-only row can be marked skipped when the experiment succeeds.

## Read-only evidence

- For Rust or retrieval use the skills linked from [AGENTS.md](../../../AGENTS.md). Read verifier guidance from the pinned base.
- Run the exact replay once under read-only conditions before submission. Prepare the contract's pinned inputs. If the verifier cannot build, pin hosted replay before claiming and include required CI wiring in scope.
- For mutable tests, prepare exact hosted CI metadata and log in the [controller evidence directory](../../../engineering/controller.md#prepare-review-evidence). Run `attempt --role verifier --pr NUMBER`.
- For range changes, replay a disposable coordinate-shifted binary and record the failing assertion. For grounded-answer changes, show the scorer rejects a plausible wrong citation. Build or cache evidence alone cannot prove grounding. Preserve supplemental evidence after temporary fixtures are gone.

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
