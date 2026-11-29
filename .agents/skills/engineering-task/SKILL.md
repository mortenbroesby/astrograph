---
name: engineering-task
description: Execute or independently verify one approved Astrograph roadmap contract in a linked worktree.
---

For Rust tasks involving ownership across calls, error semantics, adapter boundaries, bounded reads, dependencies or performance, use [Rust development and review](../rust-development-review/SKILL.md) during implementation and independent verification.

1. Read the task queue, its linked acceptance criteria and the latest draft PR or issue handoff. Resolve the approved contract revision from the reviewed main revision. Record the exact object ID.
2. Install [the trusted controller](../../../engineering/controller.md) from the approved Git object. In the assigned worktree use that controller for `status` and every state transition. Select with `next --base SHA` and claim with `start --base SHA`. Use an existing claim on resume. Never substitute a second checkout for a live owner.
3. Run the bounded native attempt. Review the changed paths and commit the scoped result. Capture the candidate SHA, tool failure and retry evidence. Interruptions must be reconciled against Git and the existing claim before starting more work.
   If you improve guidance, describe the concrete example in the PR and check that following the revised text leads to the intended action. Include a closely related edit in the task PR when the contract permits it. Otherwise carry the edit in a focused follow-up PR. If the remedy is still uncertain, use the [friction workflow](../../../.friction/README.md) to record what would test it.
4. Submit the candidate using the runner. On a clean checkout run `python3 -B engineering/gate.py --revision "$(git rev-parse HEAD)"`. Compare against the frozen contract and base checks. Have a separate read-only agent inspect source, tests, and at least one negative case. Record its verdict against the exact candidate.
5. Open a draft PR with acceptance criteria, check results and known gaps. Read back its head SHA and CI run. Report passed, failed, skipped, unavailable and unverified explicitly when applicable. Follow the PR through review and CI. When either requires changes, revise the candidate, push it, and obtain fresh evidence on the new head. After an interruption, read the current PR state, outstanding reviews and checks before resuming.
6. When validation changes, obtain separate review of those changes. Use the trusted base's engineering/review_scope.py on base and candidate to identify protected paths. Use the trusted controller’s ready command to check the exact open PR after marking the PR ready for review. Run the controller’s `merge PR` to squash the verified head and `integrate PR` to confirm delivery. Escalate approval for deployment, permissions and destructive operations. Resume the next approved task only after its dependencies are accepted.

## Check product alignment at selection and integration

Before claiming a new contract, compare the current roadmap milestone, live backlog and controller ledger with the observed developer problem. In the contract record the kind (product, evaluation or harness), observed gap, expected developer benefit, dependency or decision gate, reason for its priority, smallest useful change and observable acceptance. A merged or abandoned historical claim remains in the ledger. Reuse the existing contract and OpenSpec before creating a new one. For a supporting optimization, identify the blocked developer journey or comparative baseline that justifies taking it ahead of product work.

At verification, report which developer action now succeeds, the evidence for that result, unresolved cases and what evidence could reverse the choice. At integration, update the backlog with the observed outcome and inspect the next eligible contract again. If a technically correct change misses its product criterion, record the failed trial and revise or defer the next slice. A successful build, cache hit or smaller response alone cannot settle a grounded-answer claim.

If the read-only verifier cannot build the candidate, pin the hosted replay command before claiming and check that the approved write scope covers any missing CI wiring. [Binding review #319](https://github.com/mortenbroesby/astrograph/pull/319) required a companion workflow change to authenticate the candidate binary.

For a read-only verifier, exercise the exact replay command once under read-only conditions before submission. Prepare the pinned binary, source export, external decoder or tokenizer, and divergent fixture worktrees when the contract uses them. For a source-range change supply a disposable coordinate-shifted binary and record the assertion that rejects it. For mutable tests, supply the matching hosted verify log and metadata through the [controller’s local evidence directory](../../../engineering/controller.md), then use `attempt --role verifier --pr NUMBER` so the read-only verifier can inspect the job steps. When a criterion concerns a grounded answer, submit a plausible wrong citation to the established answer scorer and check its rejection reason. Preserve the evidence needed to reproduce any supplemental review check after the temporary worktree is gone.

For an ordinary verifier that must inspect a published GitHub issue comment, set the numeric `publication_issue` in the reviewed contract. Prepare the fixed ignored receipt in the claimed worktree. This example uses the public scaling result on issue #238. Substitute its comment ID only when the frozen contract permits the destination issue.

```sh
mkdir -p target/replay-review
gh api repos/mortenbroesby/astrograph/issues/comments/7256322201 |
  python3 -c 'import hashlib,json,sys
raw=json.load(sys.stdin)
comment={k:raw[k] for k in ("id","html_url","issue_url","body","updated_at")}
canonical=json.dumps(comment,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
print(json.dumps({"comment":comment,"sha256":hashlib.sha256(canonical).hexdigest()}))' \
  > target/replay-review/publication.json
```

Run the installed controller’s `attempt --role verifier --pr NUMBER`. It matches the canonical projection against the live repository and the contracted issue before charging the attempt. The offline reviewer can recompute the digest and inspect the matched publication. If it changed, inspect the difference before rebuilding the receipt. Omit the optional file for the usual CI-only review.
