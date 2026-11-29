---
name: engineering-task
description: Execute or independently verify one approved Astrograph roadmap contract in a linked worktree.
---

For Rust tasks involving ownership across calls, error semantics, adapter boundaries, dependencies or performance, use [Rust development and review](../rust-development-review/SKILL.md) during implementation and independent verification.

1. Read the task queue, its linked acceptance criteria and the latest draft PR or issue handoff. Resolve the approved contract revision from the reviewed main revision. Record the exact object ID.
2. Install [the trusted controller](../../../engineering/controller.md) from the approved Git object. In the assigned worktree use that controller for `status` and every state transition. Select with `next --base SHA` and claim with `start --base SHA`. Use an existing claim on resume. Never substitute a second checkout for a live owner.
3. Run the bounded native attempt. Review the changed paths and commit the scoped result. Capture the candidate SHA, tool failure and retry evidence. Interruptions must be reconciled against Git and the existing claim before starting more work.
4. Submit the candidate using the runner. On a clean checkout run `python3 -B engineering/gate.py --revision "$(git rev-parse HEAD)"`. Compare against the frozen contract and base checks. Have a separate read-only agent inspect source, tests, and at least one negative case. Record its verdict against the exact candidate.
5. Open a draft PR with acceptance criteria, check results and known gaps. Read back its head SHA and CI run. Report passed, failed, skipped, unavailable and unverified explicitly when applicable. Follow the PR through review and CI. When either requires changes, revise the candidate, push it, and obtain fresh evidence on the new head. After an interruption, read the current PR state, outstanding reviews and checks before resuming.
6. When validation changes, obtain separate review of those changes. Use the trusted base's engineering/review_scope.py on base and candidate to identify protected paths. Use the trusted controller’s ready command to check the exact open PR after marking the PR ready for review. Run the controller’s `merge PR` to squash the verified head and `integrate PR` to confirm delivery. Escalate approval for deployment, permissions and destructive operations. Resume the next approved task only after its dependencies are accepted.
