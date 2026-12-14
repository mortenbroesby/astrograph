# Start the trusted controller

Set `APPROVED_HARNESS` to the full reviewed controller SHA from main. A bootstrap trial can use a reviewed PR head. Use the reviewed controller, acceptance policy and review scope for all candidate checks. Install outside the task worktree and keep the installation and Git objects outside worker writes. Treat a full-access worker as trusted infrastructure and withhold autonomous advancement.

```sh
test "$(git rev-parse "$APPROVED_HARNESS^{commit}")" = "$APPROVED_HARNESS" || exit 1
control="$(git rev-parse --path-format=absolute --git-common-dir)/astrograph-controllers/$APPROVED_HARNESS"
mkdir -p "$control"
git show "${APPROVED_HARNESS}:engineering/runner.py" > "$control/runner.py.tmp" &&
  mv "$control/runner.py.tmp" "$control/runner.py"
python3 -I -B "$control/runner.py" status
```

## Delivery records

| Question | Governing record |
| --- | --- |
| Which developer action matters next? | [Roadmap](../specs/roadmap.md) and [priority index](BACKLOG.md#priority-index) |
| What must the action do, including on failure? | [OpenSpec](../openspec/README.md) capability and story |
| What can this worker change and prove? | [Approved contract](tasks.json) pinned at claim |
| Who owns the work and what passed verification? | Controller ledger and immutable receipts |
| What changed and why? | Original delivery PR with head-specific checks and review |
| What happened after integration? | Linked [OpenSpec replay](#replay-after-integration) and backlog disposition |

Preserve owner holds when ranking or selecting work. When records disagree, leave the affected fact unresolved until it can be checked against its governing record.

## Retire task contracts

At cleanup, compare the [queue](tasks.json) with controller receipts, active reservations, owner holds and open replay checklists. Keep unresolved obligations in the queue. Approval alone never establishes completion. Preserve the six frozen Frontend Lab inputs at their original path because their readers authenticate their own source. The controller excludes these inputs from selection.

Move a reviewed batch of original records to the end of [the archive](tasks.archive.json) in queue order. Leave existing history and retained records unchanged. Keep new approvals separate from retirement. Run the following from the repository root with the full pre-retirement commit SHA in `BASE`.

```sh
PYTHONPATH=engineering BASE="${BASE:?set the base SHA}" python3 -B -m unittest discover -s engineering/checks -p test_task_archive.py
python3 -B -m unittest discover -s engineering -p runner_test.py
```

Recheck live claims and the base before merging. Use the installed controller's `diagnose --base SHA --task ID` to distinguish a retired task, a frozen input and an unknown ID. The returned path belongs to the pinned revision. Dependencies still need integration receipts and any required outcome. An archive entry grants no credit.

## Coordinate linked worktrees

Use the installed script for each command below. Use a clean linked worktree and separate branch for each live contract. Changing controller versions requires a separately reviewed SHA.

1. Run `status` to check clone-wide ownership. Resume an existing claim. Otherwise use `next --base SHA [--task ID]` to select and `start` with the same arguments to reserve and pin the contract. Selection is advisory.
2. Run `attempt --role implementer`, commit the scoped result and `submit`. For failed CI or review, [diagnose the blocker](#diagnose-a-blocker) first. Use `revise --feedback TEXT` with bounded, sanitized evidence for a reproduced in-scope defect and rerun the needed steps.
3. Run the exact-candidate gate and prepare [read-only review evidence](#prepare-review-evidence). After hosted CI passes, use `attempt --role verifier --pr NUMBER`. Record failed local checks.
4. Complete [candidate review](#review-the-exact-candidate) and mark the PR ready when its prerequisites pass. With accepted exact-head independent verification and all current checks passing, run `ready PR`, then `merge PR` to squash with an exact-head match. After GitHub reports the merge, run `integrate PR`. After interruption check GitHub before retrying.

Use [diagnostics](#diagnose-a-blocker) when the next step is unclear. For a changed base, legacy registry, or exhausted claim, use [migration and refresh](#migrate-or-refresh) or [owner-authorized recovery](#recover-or-archive-a-claim).

### Review the exact candidate

Assign a read-only review pass to the implementer or a designated reviewer. Specify the exact candidate SHA, frozen contract and scoped diff in the review prompt. Ask for correctness, regression and security findings with source evidence. Record the reviewed SHA and disposition in the PR. Address actionable findings and repeat the review on a changed head.

The independent verifier still checks every frozen criterion on the same head and supplies the receipt used by the controller. Do not request or wait for external PR code or security reviews. Proceed through the existing GitHub mergeability and exact-head CI checks.

The controller loads worker instructions from the frozen base. Inspect changed role prompts and guidance as candidate source. When reviewing a delivery decision, record the governing record, next action and alternative ruled out.

The conditional native declaration check can be skipped when its scope check passes in the latest verified attempt of the same engineering run. The controller confirms that GitHub reports every required check as passing. Failed, cancelled, pending, or other skipped checks still block delivery.

### Diagnose a blocker

| Need | Command |
| --- | --- |
| Explain eligibility or a blocking claim | `diagnose --base SHA [--task ID]` |
| Explain the current claim or role budget | `diagnose [--role implementer\|verifier]` |
| Inspect a claim from another workspace or archive | `diagnose --claim UUID` |
| Check an existing review against an exact PR and CI | `diagnose [--claim UUID] --pr NUMBER` |

Selection diagnosis counts approved and eligible rows at the pinned base, grouped by reason for the requested scope. With no eligible row, inspect its blockers and recorded owners. Claim diagnosis reports a missing worktree separately from an unresolved path. An unreadable, malformed or non-directory path is unresolved. Reconcile either result with the recorded owner and keep the existing reservation.

Diagnostics are advisory and read-only, including on an idle clone. They read GitHub only with `--pr`. Run the reported action from the owning workspace and recorded branch. The action repeats its checks. A present process group signals a wait for the supervisor. Establish its identity separately. Reconcile unresolved process evidence before relaunching.

Start from the ledger and previously checked original PR. Preserve the owner, claim, branch, PR and attempt history. Check the original PR live before mutation, including when a handoff names a different PR. Leave unavailable live state unresolved. A closed original blocks mutation. Keep the original PR through reconciliation. Reconcile a matching merged original and qualifying receipt through integration, then check the [linked replay](#replay-after-integration). A changed owner or incompatible pin stops the affected action for reconciliation.

For an awaiting-review claim, the advisory keeps the role, attempts used and remaining, and per-attempt runtime limit visible with or without a PR number. Claim-only diagnosis shows a PR as `previously-checked` when verifier supervision checked its hosted evidence for this exact candidate. With no matching record, the reference is `unknown`. A supplied PR reference stays unconfirmed until the existing readiness, integration or successor checks establish the match. If it differs from the previously checked PR, `pr_reference_conflict` shows the supplied number and its check status alongside the recorded reference. An accepted exact-head receipt routes to the existing live checks.

Use the controller's recorded prerequisites and the exact report snapshot to choose the next action.

- Restore missing replay evidence on the same head. Correct incomplete report rows with independently attributable evidence. Require a concrete changed input for a retry and keep the recorded attempt limits.
- Correct an independently reproduced in-scope defect on the same delivery. A [strict-base refresh](#migrate-or-refresh) requires fresh exact-head checks even if the scoped files are byte-identical.
- With original PR identity, the current accepted receipt and matching exact-head CI established, continue candidate review and the existing `ready`, `merge` and `integrate` checks, including after acceptance on the final attempt.
- An older-head receipt cannot advance a changed head. Restore a missing or altered accepted report from bound evidence or leave it unresolved. Older unbound reports and ambiguous records remain unresolved.
- A final rejection without a usable receipt goes to the matching reviewed successor or [owner-authorized recovery](#recover-or-archive-a-claim) after diagnosis. Launcher `unavailable` and `timeout` outcomes identify different observations. Route a frozen criterion requiring a future squash to reviewed contract correction.

### Replay after integration

For a delivery with a required merged replay, put an unchecked item with the replay owner, action and expected result in its OpenSpec delivery checklist. Include the repository-relative `tasks.md` path in the frozen `specs` and set `merged_replay.checklist` to that path. Set `merged_replay.section` to the lowercase hyphen-separated anchor of one plain level-two heading such as `## Installed Replay` → `installed-replay`. Use single spaces between ASCII words or numbers, outside fenced blocks and comments.

After integration, use `diagnose --claim UUID` from any linked workspace in the clone. The advisory identifies the checklist and its pinned revision alongside the archived receipt. Open the current checklist or its archived copy to see the replay state. Run an outstanding replay against the receipt's `merge_commit`, record failed observations, and check off the item when the expected result passes. Reconcile an unavailable checklist or unbound receipt before running the replay.

### Scope and acceptance pins

Run contracts concurrently when scopes, dependencies and explicit conflicts permit. Serialize measurements that require a quiet host. Coordinate separate clones and machines through the issue and draft PR before claiming.

A plain `write_roots` path owns one file. A trailing `/` owns its descendants at path boundaries. Equal paths, overlapping subtrees and file/directory collisions conflict. Similar sibling names can coexist. Plain and refreshed submission and recovery use the same path rules. Recovery is limited to previously submitted paths.

Pause affected work when a change needs an unreserved path. Route it for reviewed scope correction and recheck conflicts before writing. Keep the existing owner decisions for changes of scope or authority.

Pin narrow acceptance documents in `specs`. Put mutable scheduling links in alignment context. The selected contract, including that context, stays frozen. Leave broad pins on live claims for owner reconciliation.

## Migrate or refresh

- Migrate an idle legacy registry before starting work. Agree the reviewed controller SHA with active owners and finish or reconcile live legacy work with its installed controller. Once quiescent, run `migrate` and compare the integrated and abandoned receipts before and after.

Diagnose from the owning worktree before changing a submitted delivery. Keep its claim and original PR. If the accepted head and its checks still qualify, continue to `ready` and `merge` on that head, including after the final verifier attempt. If the PR already merged, reconcile through integration and any linked replay. Route recovery-only claims and deliveries that would need a new verification beyond the remaining budget through [diagnosis and recovery](#recover-or-archive-a-claim). An unsubmitted task follows the ordinary implementation and submission sequence.

For an ordinary submitted delivery that needs a strict-base refresh, check the frozen contract and acceptance pins against reviewed main. Check the remaining implementer and verifier budgets before revising. Run `revise --feedback TEXT` at the submitted head, then rebase onto the reviewed tip. Submission requires the latest attempt to be a successful implementation session. If the latest attempt was a verifier, run a bounded `attempt --role implementer` and inspect the worker's report and scoped writes before resubmitting.

Run the gate on the clean refreshed head and use `submit --integration-base SHA` with the full reviewed base SHA. Fetch any newer default tip needed for proof. The controller checks default-branch history and frozen pins at the integration base, candidate and observed tip. Reconcile changed pins. Update the original PR and obtain fresh exact-head checks and independent review. Plain `submit` uses the claim base.

## Declare mechanical launch prerequisites

A reviewed contract may pin prerequisites per role.

```json
"prerequisites": {
  "implementer": {"executables": ["python3"]},
  "verifier": {"executables": ["git"], "readable_files": ["target/replay-review/ci.json"]}
}
```

Both roles accept `executables` and `readable_files`. Each of these lists permits 16 distinct names of up to 256 characters. Only the verifier also accepts the `candidate_replay` pair described below. Executables are bare PATH names. File paths may be absolute or relative to the worktree without traversal or dot components. Use ASCII letters, digits, underscore, dot, plus and hyphen, with slashes for file paths. Changes require separate contract review.

A nonempty declaration uses the built-in native role profile, managed requirements, worktree cwd and the same pinned shell environment for the probe and worker. The environment is limited to the available PATH, HOME, TMPDIR, LANG and LC_ALL. Workspace network access is disabled. The fixed probe resolves executables without running them and checks readable files with a nonblocking open. It allows ten seconds and 4096 bytes of stdout. Use a trusted Codex CLI supporting the profiles and `--include-managed-config`. Sandbox errors fail closed.

For verifier tasks that depend on a prepared binary replay, declare `"candidate_replay": ["target/replay-review/result.json", "target/release/astrograph"]` under verifier prerequisites. The first file is a JSON object (up to 1 MiB) with `candidate` equal to the submitted Git SHA and `binary_sha256` equal to the digest of the second regular file (up to 256 MiB). A mismatch consumes no verifier attempt. This checks local receipt consistency. The independent verifier still establishes build provenance, replay coverage and correctness.

Check `status` for the last eight `preflight_failures`. Records give role, time, reason and declaration indices. `probe-failed` means readiness could not be established. Correct setup and retry the same claim. A failed preflight launches and charges no worker. A launched rejection consumes an attempt.

For native profile evidence run `python3 -B engineering/runner_test.py --native-preflight` from the unsandboxed controller. It runs the real probe and two ephemeral provider sessions. Save its JSON receipt in OpenSpec and match its hashes to the reviewed sources. The receipt requires a successful execution event for the fixed test command. Read-only verifiers inspect the host receipt. Ordinary tests use deterministic controls. The receipt demonstrates the tested command's permissions.

## Prepare review evidence

Use ignored regular files under `target/replay-review/` in the claimed worktree.

| File | Input |
| --- | --- |
| `ci.json` | `gh run view RUN --repo mortenbroesby/astrograph --json headSha,conclusion,jobs` |
| `verify.log` | `gh run view --repo mortenbroesby/astrograph --job VERIFY_JOB_ID --log` |
| `publication.json` | A receipt for the frozen `publication_issue`. Use the [single-comment recipe](../.agents/skills/engineering-task/SKILL.md#publication-receipt) or the chronology format below. |
| `jobs.json` and `job-ID.log` | A JSON array of up to four numeric job IDs and their raw `gh api repos/mortenbroesby/astrograph/actions/jobs/ID/logs` responses, up to 4 MiB each. |

The controller matches CI metadata to the exact PR head, run and verify job. Local logs must match GitHub bytes. Missing or stale CI metadata falls back to the verified CI URL. Baseline job logs may come from an earlier submitted commit between base and candidate. Candidate jobs must come from the verified engineering run. Use the [benchmark replay checks](../benchmarks/README.md) to verify any supplemental provider source or named trial fixtures.

Match evidence to each frozen criterion. For a check that needs writable files or process state outside the verifier sandbox, use the controller-matched hosted gate and confirm from the verified log that the required test ran and passed. Independently inspect the exact candidate and replay the relevant cases that run read-only. Exclude stale or unrelated artifacts from grading. Keep missing required observations unverified and route proof that requires the future squash to the [post-integration checklist](#replay-after-integration).

For chronology, write an object with a `comments` array of one to twelve distinct receipts. Each contains `comment` with `id`, `html_url`, `issue_url`, `body`, `created_at` and `updated_at`, plus `sha256` of canonical UTF-8 comment JSON with sorted keys, preserved Unicode and compact separators. The controller checks the live comments and contracted issue before launch. Compare timestamps with independent generation and dispatch records.

A successful `ready` stores the candidate, PR, base branch and run ID. If GitHub omits the workflow association after a squash, `integrate` can use that exact saved association and still checks the latest run attempt, both jobs, merged head and review. For a merged claim without a saved association, the controller downloads the exact run attempt from GitHub. Both required jobs’ scheduler logs must identify the PR, and its event history must show no manual or automatic retarget. Use `diagnose --pr NUMBER` in the owning worktree, then `integrate NUMBER` when available. Owner-authorized archival remains available if the evidence cannot be established.

## Qualification outcomes

Freeze `"allowed_outcomes": ["stopped", "qualified"]` or a nonempty subset. Keep qualification and measurement in separate contracts. Accept a contract-permitted stop when all frozen observations and compliance with the stop rule are verified. Withhold qualification and measurement credit for a stop. A missing required observation remains unverified. Changing a live acceptance contract requires reconciliation.

The verifier adds an allowed `name`, nonempty `evidence` and boolean `measured_savings` set to `false`:

```json
{"outcome":{"name":"stopped","evidence":"Pinned observations fail the frozen gate; required stop verified.","measured_savings":false}}
```

Reject unsupported savings claims in the candidate itself. The controller binds the verified outcome and digest to the same report bytes and exact candidate. Normal verification gates still apply.

Gate comparison with `"depends_on": ["qualification@qualified"]`. A stopped or outcome-less receipt leaves the gate closed. Use an outcome-aware controller for this dependency. Older controllers leave it blocked. The separate `required_outcomes` field is rejected when nonempty. Preserve historical receipts.

## Recover or archive a claim

An unresolved attempt blocks relaunch. Check the process and keep the existing claim. Preserve the PR handoff before recovery.

After [diagnosis](#diagnose-a-blocker), follow a matching reviewed successor from the owning thread and worktree. When a submitted claim needs recovery and no matching successor covers it, ask the owner to approve one fresh verification in the owning chat or the chat coordinating delivery. Include the claim ID, previously submitted SHA, proposed SHA, and SHA-256 of the sanitized `target/replay-review/recovery.txt`. Explain that recovery archives the prior attempts, keeps the workspace's reservation, and permits one new exact-head verifier attempt. Use the chat's human-in-the-loop input when available. Record an explicit approval already given for this recovery.

When the owner is in a coordinating chat, include authorization to relay the decision to the owning session in the same question. After an affirmative reply, send the owning supervisor the exact recovery values and a reference to the source chat and decision. The supervisor reads the original human reply from the trusted chat history and checks the scope against the live claim and evidence. A proposed option, an agent summary, or a request to merge is insufficient. If the reply is unavailable, the values have changed, or the owner declined, leave the claim on hold. When the original decision matches, the owning supervisor writes the ordinary receipt and runs recovery in its own session. Record the source decision reference in the private handoff.

If direct delivery reports that another Codex session is using the task, send the same authorized handoff through the native session queue. Read the destination thread ID from the active claim's `owner`. Include the source thread and human reply ID, claim, previous and proposed revisions, and evidence digest in the message.

```sh
codex queue --thread "$owning_thread" --message "$recovery_handoff"
```

Record the returned queue message ID in the private handoff. A queue ID confirms enqueueing. Check the owning chat or controller status for consumption and recovery before retrying. The owning supervisor still verifies the original human reply and runs the existing recovery command.

If a recovered verifier rejects its submitted candidate, the owner can approve one further verification in chat. Bind the new receipt to the active recovery claim and its submitted revision. Each archived claim retains its attempts, authorization and link to its predecessor.

When a verifier accepted the submitted head and Codex subsequently found a defect,
keep the PR on that head while preparing a scoped descendant locally. Put the PR
number in the JSON recovery evidence field `pr`. In `external_findings`, map each
original inline finding ID (a decimal string) to the SHA-256 of its full UTF-8
GitHub comment body. The controller checks the PR, accepted review and original
finding provenance before archival. Obtain fresh approval for the previous and
corrected commits and the digest of that evidence. Push the correction after
recovery and run the independent verifier against its exact hosted checks.

From the clean owning branch at the approved candidate, save a private JSON receipt outside the worker checkout with these fields:

```json
{
  "action": "recover-review",
  "owner": "<owning CODEX_THREAD_ID>",
  "claim": "<prior claim ID>",
  "previous": "<previously submitted SHA>",
  "candidate": "<approved candidate SHA>",
  "evidence_sha256": "<recovery.txt SHA-256>"
}
```

Run `recover-review --approval FILE` with the reviewed installed controller, then `attempt --role verifier --pr NUMBER` after exact-head CI succeeds. The controller checks the owning chat thread, approved values, repository scope and process state. The local receipt records approval obtained by the supervising agent in chat. The controller has no direct access to the transcript. Keep receipt creation outside worker execution.

On verifier exhaustion, run `diagnose --pr NUMBER` before requesting owner recovery. Diagnosis first checks for usable exact-head verification. Otherwise it checks the approved successor tuple on current main against the preserved PR. A remote failure requires retrying the check. Run the reported supersession in the owning thread and worktree.

For a submitted claim replaced by an approved successor, include a `supersedes` object in the successor queue row with the predecessor task ID (`task`), claim UUID, submitted `candidate` SHA and `pr` number. Use keys `claim` and `pr` for the UUID and number. Once this change is reviewed and merged, fetch main and run `supersede SUCCESSOR_TASK_ID` with the reviewed controller in the clean original worktree and owning chat. The controller checks the live default branch and preserved PR, archives the history and releases the reservation. Start the successor normally. This handoff needs no issue comment and gives no completion credit to either task.

Previously issued GitHub receipts can still use the legacy commands:

- **Archive** with `abandon COMMENT --claim UUID`. Only the owner can authorize it on issue 167 with `Abandon Astrograph claim UUID`. A removed worktree can be located with clone-wide `status`. Archival preserves attempts and releases the lease without completing the dependency.
- **Reissue review** from the idle workspace that archived the claim and its original branch, with a clean checkout. The archive must contain a submitted candidate and end with a verifier attempt. Prepare sanitized `target/replay-review/recovery.txt` up to 1 MiB and hash its bytes with SHA-256. The owner posts `Reverify Astrograph claim CLAIM at HEAD with evidence SHA256` on issue 167. Run `reissue-review CLAIM COMMENT_ID`, then `attempt --role verifier --pr NUMBER`. The new claim permits one fresh read-only attempt and keeps the original criteria and historical reports.
- **Review a correction** with `Reverify Astrograph claim CLAIM corrected from ORIGINAL to HEAD with evidence SHA256`. HEAD must descend from ORIGINAL with a nonempty diff limited to previously submitted paths in frozen scope. Fresh exact-head CI and independent review still apply.

Recovery JSON can include a `github` map of up to four REST resources. For `issues/comments/ID`, supply `id`, `html_url`, `issue_url`, `body` and `updated_at`. For `releases`, supply the first page with `id`, `tag_name`, `draft` and `prerelease`. The controller verifies the listed fields before launch. Other evidence needs its own provenance.
