# Start the trusted controller

Select the reviewed controller commit from main. During bootstrap the PR head may be used for a trial only. The controller, acceptance policy and review scope are trust inputs. A candidate under evaluation cannot select its own controller. Install from the reviewed Git object into the shared Git directory, outside the task worktree. The following example expects a POSIX shell and a reviewed full SHA in APPROVED_HARNESS.

```sh
test "$(git rev-parse "$APPROVED_HARNESS^{commit}")" = "$APPROVED_HARNESS" || exit 1
control="$(git rev-parse --path-format=absolute --git-common-dir)/astrograph-controllers/$APPROVED_HARNESS"
mkdir -p "$control"
git show "${APPROVED_HARNESS}:engineering/runner.py" > "$control/runner.py.tmp" &&
  mv "$control/runner.py.tmp" "$control/runner.py"
python3 -I -B "$control/runner.py" status
```

Invoke that same absolute script for next, start, attempt, submit, revise and integrate. The contract base is pinned when the claim starts. A changed controller requires a separately reviewed SHA. Git object storage and the controller directory must be outside the worker's write sandbox. A worktree alone provides no OS-level protection. Treat a full-access worker as trusted infrastructure and withhold autonomous advancement.

The local queue is sequential across worktrees belonging to this repository. Do not run a second controller on a different machine for the same issue. A fresh machine can recover the branch, contract, evidence and review state from the draft PR. Reconcile the previous attempt before reissuing a side effect.

After an exact-head CI or review failure, run revise --feedback with a bounded, sanitized failure description. The worker receives that evidence on its next attempt. Mark the PR ready for review, then run `ready PR`. The command reads GitHub, checks the submitted candidate and independently verifies review and CI. Run `merge PR` to repeat the checks and squash the exact head. Run `integrate PR` after GitHub reports it merged to release the next eligible contract. If the session stops during merge, check the remote PR state before retrying.

An exhausted claim must be reconciled. The owner can authorize archival by posting the exact claim identifier on issue 167 as specified by the runner's abandon command. The controller archives the attempted work and releases the lease without crediting the failed task as a completed dependency. Preserve the issue and PR handoff before archiving.

A read-only verifier may be unable to create fixture directories. After exact-head CI succeeds, run attempt --role verifier --pr NUMBER. The controller checks the GitHub head, workflow and job before giving the reviewer its CI evidence. Keep failed local checks visible. The ready command independently rechecks CI at the merge boundary.

A successful `ready` saves the candidate, PR number, target branch and CI run
ID in the claim ledger. After a squash merge GitHub may return an empty PR
association on the workflow run. In that case `integrate` can use the saved
association for that same run. It still queries the latest attempt and both
jobs and checks the merged PR and independent verifier receipt.
The archived evidence records the candidate and the GitHub merge commit.
A changed PR head requires fresh verification. An older claim missing this
checkpoint needs live PR association evidence or explicit archival.
