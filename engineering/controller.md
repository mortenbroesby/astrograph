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

## Coordinate linked worktrees

Use a separate linked worktree and branch for each active contract. Run `status` before selecting work and inspect active claims across the clone. Use `next --base SHA` to see an eligible contract or `next --base SHA --task ID` to check a specific one. Claim from the clean worktree using `start` with the same arguments. Selection is advisory until the reservation succeeds.

Use the installed controller's `diagnose --base SHA [--task ID]` to explain
selection. Its task rows use the selector's approval, dependency outcome and
conflict rules, and include the blocking claim, owner, base and candidate when
available. Integrated, abandoned, unapproved and unknown tasks remain distinct.
The top-level action also identifies an existing local claim that must be
resumed before selecting again. Availability does not reserve a task or prove
that the checkout is clean and ready for `start`. A present idle v1 registry
requires `migrate`; an active v1 claim must finish through its installed legacy
controller first. Neither case is treated as an absent registry. Abandoned
claims point to archive inspection or another task; review reissue requires a
submitted candidate, verifier history and the recovery checks below.

Use `diagnose` for the current claim, or `diagnose --claim UUID` from another
workspace or after archival. Add `--role implementer|verifier` to inspect that
role's budget. A present process group means wait for the supervisor; it does
not authenticate process identity or establish progress. Missing or inaccessible
process evidence requires reconciliation, and an unresolved attempt continues
to block relaunch. Only the owner can authorize archival or review reissue.

For a submitted candidate with an existing verifier receipt, add `--pr NUMBER`.
Diagnosis reuses the trusted ready/integrate review, exact-head, current CI and
mergeability checks. It recommends `integrate` for a matching merged PR only
when those checks pass, including the saved CI association when required.
Missing PR input, mismatched candidates or receipts, failed checks and remote
uncertainty remain explicit. An exhausted budget does not prevent reconciliation
with an already accepted exact-candidate receipt. A diagnosis never saves a
ready checkpoint, creates a claim, launches a role, merges or integrates.
Run the reported action from the owning workspace and recorded branch; the
trusted action repeats its checks and can reject a changed snapshot.

Diagnosis does not create the registry, workspace identity or locks, even in
an idle clone. It disables optional Git writes, including index refresh by
`git status`. It reads local evidence and, only with `--pr`, GitHub state.
The snapshot is advisory and may span concurrent changes; retry diagnosis if
the owning controller changes state during the read. It does not repair state,
replace owner authorization, probe declared launch prerequisites or establish
acceptance on its own. Correct setup and evidence using the existing workflow.

Workers can run concurrently when their contracts have disjoint write scopes and satisfied dependencies. Declare narrower write roots when the work genuinely has separate ownership. Serialize performance measurements that require a quiet host even if the contracts can run concurrently. The shared registry covers linked worktrees of this clone. Coordinate separate clones and machines through the issue and draft PR before taking ownership.

A `write_roots` entry without a trailing slash owns exactly that path. An entry
ending in `/` owns descendants of that directory at path-component boundaries,
not a file replacing the directory itself. Plain submission, refreshed submission
and recovery use this same ownership rule; recovery also remains limited to
already submitted paths. Reservation rejects equal paths, overlapping subtrees
and Git file/directory collisions in either order. Similarly named sibling files
and trees can be reserved independently. Explicit conflicts and dependencies
still apply.

For prospective contracts, put the narrow, immutable documents defining
acceptance in `specs`. Refresh compares their Git tree entries with the original
claim base at the integration base, candidate and observed default-branch tip.
Keep mutable roadmap, backlog and scheduling links in the contract's alignment
context instead of `specs`, unless changes to those documents should deliberately
require acceptance reconciliation. The complete selected contract remains frozen,
including its alignment context; scheduling content can advance outside that
contract. An existing broad pin still requires owner reconciliation; do not
remove or narrow pins on a live claim to bypass a rejection.

For an upgrade, tell active owners which controller revision will take over. Finish or reconcile live legacy claims using their installed controller. From a quiescent clone, run the reviewed new controller’s `migrate` command, then inspect `status` and compare the integrated and abandoned receipts with the pre-migration snapshot. All owners should use the same reviewed installation. Recover an interrupted attempt through its claim and recorded process evidence.

If the default branch advances during a claim, fetch and rebase the task branch onto its reviewed tip. Run the candidate gate again, then use the trusted controller's `submit --integration-base SHA` with the full reviewed commit SHA. The controller verifies it belongs to GitHub's current default branch history, descends from the claimed base and is present in the candidate. Fetch any new upstream tip needed for that proof. An unrelated merge during verification can advance the tip. The controller compares the frozen contract and linked specifications at the integration base, candidate and observed tip before checking the candidate's paths against its original write scope. Changes to the claimed contract or its specifications require reconciliation. Successful submission records both revisions and the new candidate still needs independent review and CI. Plain `submit` continues to compare with the original claim base.

After an exact-head CI or review failure, run revise --feedback with a bounded, sanitized failure description. The worker receives that evidence on its next attempt. Mark the PR ready for review, then run `ready PR`. The command reads GitHub, checks the submitted candidate and independently verifies review and CI. Run `merge PR` to repeat the checks and squash the exact head. Run `integrate PR` after GitHub reports it merged to release the next eligible contract. If the session stops during merge, check the remote PR state before retrying.

An exhausted claim must be reconciled. For a removed worktree, use repository-wide status to locate its claim and pass its UUID with `abandon COMMENT --claim UUID`. The owner can authorize archival by posting the exact claim identifier on issue 167 as specified by the runner's abandon command. The controller archives the attempted work and releases the lease without crediting the failed task as a completed dependency. Preserve the issue and PR handoff before archiving.

A read-only verifier may be unable to create fixture directories. After exact-head CI succeeds, run attempt --role verifier --pr NUMBER. The controller checks the GitHub head, workflow and job before giving the reviewer its CI evidence. Keep failed local checks visible. The ready command independently rechecks CI at the merge boundary.

## Declare mechanical launch prerequisites

A reviewed contract may optionally freeze prerequisites per role:

```json
"prerequisites": {
  "implementer": {"executables": ["python3"]},
  "verifier": {"executables": ["git"], "readable_files": ["target/replay-review/ci.json"]}
}
```

Only `implementer` and `verifier`, and only `executables` and `readable_files`,
are accepted. Each list has at most 16 distinct names, each at most 256
characters. Executables are bare PATH names; file paths may be absolute or
relative to the claimed working directory. Names use ASCII letters, digits,
underscore, dot, plus and hyphen, with slashes for file paths. Traversal,
empty components, dot components, whitespace, shell syntax and extra fields
are rejected. Correct declarations through a separately reviewed contract;
editing the candidate cannot change the frozen prerequisites.

For a nonempty selected role declaration, the controller runs its own fixed
Python probe through `codex sandbox -P :read-only` (verifier) or `-P :workspace`
(implementer), including managed requirements and disabling workspace network
access. The role launch pins the corresponding built-in profile. Both use the
same working directory and a pinned shell environment containing the available
PATH, HOME, TMPDIR, LANG and LC_ALL values. Other environment variables are not
inherited by these roles' shells. The controller and Codex installation must
remain trusted and outside candidate writes. The native CLI must support these
built-in profiles and `--include-managed-config`; incompatible CLI versions
fail closed. Contracts without a nonempty declaration retain their launch
behavior. Do not substitute an unsandboxed probe when sandbox setup fails.

The probe checks PATH availability without running declared executables. It
opens declared files nonblocking and requires regular files, without reading
or transmitting contents. This establishes launch-time availability, not tool
correctness, input provenance, or continued availability after the check.
Candidate programs, shell snippets and custom probe code are never accepted.
The probe has a ten-second deadline, a 4096-byte stdout limit and discarded
stderr; its process group is terminated on completion, failure or cutoff.

On failure, `status` exposes the last eight `preflight_failures`, separate from
`attempts`. Records contain only the role, timestamp, a fixed reason code and
zero-based indices into the frozen declaration lists. `probe-failed` means the
probe could not establish readiness, including unsupported native sandbox
setup. No raw CLI output, input paths, environment or file bytes enter these
records. Correct the declared setup, then repeat `attempt` on the same claim.
A preflight failure neither launches the role nor consumes its attempt budget;
a launched rejection still consumes the normal budget and all exact-candidate
and independent acceptance checks remain required.

For host-only native evidence, run `python3 -B engineering/runner_test.py
--native-preflight` from an unsandboxed controller session. This opt-in check
runs the real probe and two ephemeral provider-backed Codex role sessions;
ordinary unittest discovery uses deterministic controls and never invokes a
provider. The role sessions retain the options generated by `codex_command`,
replace the task prompt with one fixed disposable command, and request JSON
events. A receipt requires a completed, successful command-execution event
for that exact command; assistant prose cannot satisfy it. The fixture checks
cwd, PATH resolution and execution, missing tools, readable/missing/unreadable
files, and write permission inside the fixture workspace. Fixture bytes carry
no private data. The receipt contains only boolean results, fixed metadata and
SHA-256s of the runner, test harness, executed command and fixture script.
Raw events and environment remain in bounded memory; stderr is discarded.
Each role launch is bounded to 120 seconds and 256 KiB of stdout.

Save the single JSON receipt for read-only inspection and copy it into the
change's OpenSpec evidence. Check its runner and harness hashes against the
reviewed sources. The harness stops on a native probe setup failure and never
substitutes an unsandboxed check. A read-only reviewer should inspect host
receipts rather than retry nested native sandbox setup. This demonstrates the
listed command's observed permissions; it does not prove all commands have
equivalent permissions, input provenance, or a provider's review quality.

To supply local evidence for an offline verifier, prepare ignored regular files under `target/replay-review/` in the claimed worktree before the attempt. For the current successful run, save `gh run view RUN --repo mortenbroesby/astrograph --json headSha,conclusion,jobs` as `ci.json`. Save `gh run view --repo mortenbroesby/astrograph --job VERIFY_JOB_ID --log` as `verify.log`. The controller matches the head, run and verify job against its live PR check. It names the log only when its bytes match the hosted job. Missing or stale metadata falls back to the verified CI URL.

For chronology backed by GitHub issue comments, pin the numeric `publication_issue` in the contract.
Write `target/replay-review/publication.json` as an object with a `comments` array of one to twelve
distinct entries. Each entry contains `comment` with the exact REST fields `id`, `html_url`,
`issue_url`, `body`, `created_at` and `updated_at`, plus `sha256` for the canonical UTF-8 comment JSON.
Sort keys, preserve Unicode and use compact separators. The controller rejects edited comments and matches
each entry to the contracted issue before launching the verifier. Supply all required receipts and compare
their timestamps against the study's independent generation and dispatch records. Contracts with a single
publication can use the existing top-level `comment` and `sha256` format.

For the Stage 0 replay, the controller also identifies available provider sources and named JSON trial fixtures under `matrix/`. Use the published source pins and frozen grader to validate those inputs. The verifier receives fixed relative names and reads evidence locally. See the [benchmark replay checks](../benchmarks/README.md) for the expected source identities.

A successful `ready` saves the candidate, PR number, target branch and CI run
ID in the claim ledger. After a squash merge GitHub may return an empty PR
association on the workflow run. In that case `integrate` can use the saved
association for that same run. It still queries the latest attempt and both
jobs and checks the merged PR and independent verifier receipt.
The archived evidence records the candidate and the GitHub merge commit.
A changed PR head requires fresh verification. An older claim missing this
checkpoint needs live PR association evidence or explicit archival.

## Qualification outcomes

New reviewed qualification contracts may declare
`"allowed_outcomes": ["stopped", "qualified"]` (or a nonempty subset).
Keep qualification and measured comparison in separate contracts. Keep every
qualification acceptance criterion mandatory: the verifier must establish the
observations and compliance with the frozen stop rule. Move the original
comparison criteria intact into the dependent comparison contract; a stop does
not waive a criterion in a live frozen claim. Changing an existing claim's
acceptance requires controller/owner reconciliation.

The independent exact-candidate verifier must additionally return:

```json
{"outcome":{"name":"stopped","evidence":"Pinned observations fail the frozen gate; required stop verified.","measured_savings":false}}
```

`name` must be allowed by the frozen contract, evidence must be nonempty, and
`measured_savings` must be the boolean `false`. Neither qualification outcome
establishes measured savings. The verifier must reject unsupported cost claims
in the candidate itself; structural validation of the receipt cannot adjudicate
prose or source evidence. All original criterion statuses, verdict, candidate,
receipt digest, PR, review and CI checks still apply. The verified outcome is
recorded alongside the candidate and review digest on integration, and the
complete frozen contract and report binding remain in the archived claim.
Each validation reads the report bytes once and derives both the validated
outcome and SHA-256 from that snapshot. Ready, merge and integrate compare the
digest with the earlier verifier-attempt receipt before using that outcome;
they do not reopen the report to extract it. Later report changes require
revalidation and cannot change the authenticated snapshot's outcome.

A comparison contract declares `"depends_on": ["qualification@qualified", "other"]`.
The outcome requirement must be part of the dependency string itself. The
separate `required_outcomes` field is rejected when nonempty: deployed controllers
ignore it and could admit a comparison after STOP. The string encoding keeps
those controllers fail closed: both stopped and qualified receipts leave the
comparison blocked, while unrelated eligible work remains selectable. Use an
approved outcome-aware controller to unlock a qualifying comparison; do not
seed an artificial `qualification@qualified` ledger entry. A stopped receipt or a legacy integrated receipt without
an outcome does not satisfy this gate. Other dependencies and conflicting
claims can still block selection. Existing unconditional dependencies and
ordinary receipts retain their behavior. Ordinary contracts cannot issue an
outcome. This change does not migrate or overwrite historical receipts.

For an archived submitted candidate whose verifier lacked external evidence,
prepare the sanitized receipts in the original clean worktree at
`target/replay-review/recovery.txt` (at most 1 MiB). The owner can authorize
one fresh verification on issue 167 with the exact text
`Reverify Astrograph claim CLAIM at HEAD with evidence SHA256`.
Run `reissue-review CLAIM COMMENT_ID` in that workspace with the reviewed
controller, then `attempt --role verifier --pr NUMBER`. The original claim
and rejected reports remain archived. The new claim permits one read-only
attempt on the same revision and keeps the original acceptance criteria.
Normal review, CI, merge and integration gates apply.

For recovery criteria that rely on GitHub metadata, the evidence file can
instead contain a JSON object with an optional `github` map. Keys name up to
four REST resources in this repository. For `issues/comments/ID`, include
the exact `id`, `html_url`, `issue_url`, `body` and `updated_at` fields.
For `releases`, include the first page of releases visible to the controller,
retaining `id`, `tag_name`, `draft` and `prerelease` for each. The controller
compares these fields with fresh GitHub responses before consuming a verifier
attempt. The reviewer receives the names of the matched resources. Other
evidence in the file retains its original provenance.

If independent review found a product defect, an owner can bind a corrected
descendant with `Reverify Astrograph claim CLAIM corrected from ORIGINAL to HEAD with evidence SHA256`.
Its diff from ORIGINAL must be nonempty and limited to already submitted
paths inside the frozen write scope. The original branch, contract, history,
one-attempt budget and fresh exact-head CI and independent review still apply.

For criteria depending on individual native jobs, save up to four numeric
GitHub job IDs in `target/replay-review/jobs.json` as a JSON array. Save each
raw `gh api repos/mortenbroesby/astrograph/actions/jobs/ID/logs` response as
`job-ID.log` alongside it (up to 4 MiB per file). The controller checks each
against GitHub before consuming the verifier attempt. Baseline jobs may come
from an earlier submitted commit between the contract base and candidate.
Candidate jobs must come from the verified engineering run. The verifier gets
the filename, revision, conclusion and SHA-256 of each matching log.
