## 1. P1 — Qualification stop

- [x] Freeze a disposable #372 replay with the qualifying, stopped, and unsupported savings cases. Reproduce the current contradiction.
- [x] Establish the smallest reviewed contract and receipt change. Verify that a stopped qualification integrates, the comparison stays ineligible, and a verified qualifying outcome admits it. Reject a stale receipt and unsupported cost claim.
- [x] Obtain independent review and record the disposable result without applying it to the live #372 claim.

### Disposable qualification replay

The source observation is pinned to candidate
`89a0bb87e608f3f50e1d9b50664ddba403a1f72f`, frozen at
`2333cb12761cd30bda326fcf6471d852d0ac4d36`. Under
`benchmarks/native-cli-trial/`, the SHA-256s are:

| File | SHA-256 |
| --- | --- |
| `stop-record.json` | `60b412ff584e13b036e425959a51a408f19c651c3c11c00d98fefb5b89d4de7e` |
| `results.json` | `70e42baf8392bf5f204ed6d3bf97041558bce1887b32e6937d33a177131bfc9c` |
| `freeze.json` | `94cd3d7aeb1783361da2984e8f470fd1dfbb264ecf417ba9e393e7bef1fdff70` |

Local Git object inspection reproduced six supporting answers, 0/6 strict
coverage and `STOP`, with no activated follow-up stages. Answers cited handler
lines 307–314, omitting frozen lines 305–306. These are source observations,
not a new independent grading or a repeated provider trial. The approved
contract at `7b6f3cc54b8bfc96eaa5ceb87c42c96cee737ed7` couples that required stop
to the mandatory comparison criterion. No live #372 worktree or claim is
modified by this replay.

From the repository root, run:

```sh
python3 -B -m unittest discover -s engineering -p runner_test.py -k qualification -v
python3 -B -m unittest discover -s engineering -p runner_test.py -v
```

The baseline test uses the original three criteria and a truthful stopped
receipt: the third criterion remains unverified, the verifier attempt is
rejected with `Incomplete acceptance evidence.`, and integration fails. The
after test uses a reviewed disposable split, preserving those original criteria
across the qualification and comparison. It runs start, implementer attempt,
submit, verifier attempt, ready, integrate and next through the existing runner.
It also tests duplicate integration, receipt alteration, failed CI, legacy
dependency receipts and overlapping claims. The pinned selector from
`f3dbf74def7aa8f3da895abb923f7e9e257fc9a4` reproduces the unsafe
plain-dependency baseline, then skips the encoded comparison for stopped,
qualified and legacy receipts and continues to ordinary work. The updated
selector admits only the qualified case. Different-read and post-authentication
report-swap controls exercise the receipt binding without filesystem timing.
The qualifying control changes
strict coverage to 6/6 in a separate disposable fixture; it is counterfactual
and does not reinterpret #372.

| Same stopped observation | Coupled acceptance | Reviewed split and outcome gate |
| --- | --- | --- |
| Verifier launches | 1 | 1 |
| Accepted qualification integrations | 0 | 1 |
| Comparison eligible | No | No |
| Further operator intervention needed to deliver qualification | At least one policy reconciliation | None after reviewed split |

Count launches from the disposable ledger's verifier attempts; a failed launch
is retained. The interventions row counts required manual policy decisions
after the first verdict, excluding ordinary commands, test setup and the
upfront review of the new split. It is a lower bound from the demonstrated
blocker, not a measured human-time saving. No verifier rerun was scheduled in
either fixture, so no rerun reduction or throughput gain is established.
Codex and GitHub responses are deterministic stubs; the unrelated dependency
is seeded as an ordinary integrated fixture. The focused replay cannot establish
source-grading quality, provider cost savings, warm-cache behavior or
unprompted adoption.

[PR #376](https://github.com/mortenbroesby/astrograph/pull/376) integrated
candidate `a09c335c894497d52a852781cf988fbb5fb86692` after two independent
reviews, the clean gate with 331 tests, and all seven hosted checks. The
read-only verifier used authenticated CI evidence for the disposable worktree
tests. The shared ledger still records the original trial as stopped, and a
read-only replay confirmed that this receipt leaves a qualified-only comparison
ineligible. The merged controller uses the general outcome rule.

## 2. P2 — Worker preflight

- [x] Replay one missing tool case and one missing or unreadable verifier input case.
- [x] Check the declared prerequisites in the actual role sandbox before charging an attempt. Verify the bounded diagnostic and retry behavior and confirm that real review failures still consume budget.

### Worker preflight implementation evidence (2026-12-01)

Worker base: `e730f41906fe1735f6167fcf6e1a40be213b1ceb`, branch
`harness/controller-worker-preflight`. All edits stay in the four contracted
paths; no commits, remote actions or independent verification were performed.
The worker inspected the existing runner, tests, controller guide and linked
spec before editing. The new setup/resume test first failed on the unchanged
runner: a missing declared executable still launched and charged the role.

The pinned baseline replay loads that exact Git object's runner. For each of
two disposable inputs (missing executable for implementer, missing regular
file for verifier), it executes the worker action before and after preparation.
It then repeats the identical declarations and worker action with the changed
controller. Portable controls replace only the native sandbox launcher with
an explicitly unsandboxed shim, running the controller's fixed probe. These
are mechanical launch measurements, not live model reviews or a native sandbox
proof. Paths and contents are disposable; nothing is added to the reusable
controller for these cases.

| Observation across the two matched cases | Baseline | Changed controller |
| --- | --- | --- |
| Role launches while setup is missing | 2 | 0 |
| Charged attempts through corrected successful launches | 4 | 2 |
| Verifier reruns needed after mechanical failure | 1 | 0 |
| Setup corrections performed by the fixture operator | 2 | 2 |

The separate end-to-end control runs ten failed implementer preflights, checks
zero launches and attempts and exactly eight retained diagnostics, corrects the
tool, submits a candidate, blocks on a missing verifier input, and prepares it.
Both roles then launch under the same claim. A subsequent launched review
rejection consumes the second verifier attempt; a third is refused. A competing
linked worktree cannot take the claim, and a changed candidate is rejected even
when its input is ready. Existing exact-candidate, overlap, qualification,
watchdog and recovery tests remain intact.

Commands run from the assigned repository root:

```sh
python3 -B -m unittest discover -s engineering -p runner_test.py -k preflight_setup -v
python3 -B -m unittest discover -s engineering -p runner_test.py -k preflight -v
python3 -B -m unittest discover -s engineering -p runner_test.py -v
PYTHONPATH=engineering python3 -B -m unittest discover -s engineering/checks -v
python3 -B engineering/runner_test.py --native-preflight
git diff --check
```

The full runner suite passed 36 tests; the engineering check suite passed 10.
The initial runner regression was observed before implementation. During
implementation, reusing the watchdog exposed its guard holding stdout open
until timeout; closing the guard's unused output descriptors fixed the probe
pipe lifecycle. The synthetic review fixture also initially lacked an ignore
rule for its prepared input; the existing clean-candidate check rejected it,
and the fixture now ignores `target/`, matching normal evidence preparation.
An initial check-suite invocation without `PYTHONPATH=engineering` had two
import errors; the corrected command above passed. JCodeMunch tools were
unavailable, so exploration used focused native searches and source reads.
The host also denied `ps`; the known running test session was resumed to its
terminal result before rerunning with the guard correction.

### Native profile verification

The first trusted review passed the budget and ownership controls and left
native equivalence unverified. The read-only verifier could not nest Seatbelt
and the host observation summary lacked an inspectable receipt. That review
and the corrective attempt remain in the original claim. The following
host replay provides the missing evidence without changing the runner or the
matched comparison fixtures.

From the unsandboxed Mac controller host with Codex CLI 0.162.1:

```sh
python3 -B engineering/runner_test.py --native-preflight
shasum -a 256 engineering/runner.py engineering/runner_test.py
```

All eight real preflight probes passed. Each ephemeral role used the options
generated by `codex_command` and ran one fixed command in a disposable
workspace. The harness required a matching successful command-execution
event, checked the fixture script and sentinel independently, and omitted raw
output, environment and private paths. Both roles resolved the prepared
tool from PATH and distinguished readable, missing and unreadable inputs.
The verifier was denied a write and the implementer could write. Portable
tests reject missing and duplicate events, assertion-only output, wrong
commands and nonzero exits, and they make no provider calls.

The raw sanitized JSON line below has SHA-256 `98f86fac4e9ff5c9dfadc66ee732bc3799d1eb019ea88a8807478b578cd9bd3a`, including its final newline.
The embedded source hashes match the final runner and harness.

```json
{"passed": true, "probe": [{"case": "prepared", "failed": [], "passed": true, "reason": null, "role": "implementer"}, {"case": "missing-tool", "failed": [["executables", 0]], "passed": true, "reason": "prerequisite-unavailable", "role": "implementer"}, {"case": "missing-input", "failed": [["readable_files", 0]], "passed": true, "reason": "prerequisite-unavailable", "role": "implementer"}, {"case": "unreadable-input", "failed": [["readable_files", 0]], "passed": true, "reason": "prerequisite-unavailable", "role": "implementer"}, {"case": "prepared", "failed": [], "passed": true, "reason": null, "role": "verifier"}, {"case": "missing-tool", "failed": [["executables", 0]], "passed": true, "reason": "prerequisite-unavailable", "role": "verifier"}, {"case": "missing-input", "failed": [["readable_files", 0]], "passed": true, "reason": "prerequisite-unavailable", "role": "verifier"}, {"case": "unreadable-input", "failed": [["readable_files", 0]], "passed": true, "reason": "prerequisite-unavailable", "role": "verifier"}], "roles": [{"command_sha256": "83457166c78b9356d5e4b834286426e31a968b318f906c52356c64523a53e419", "cwd_option_matches": true, "event": "item.completed/command_execution", "execution": {"cwd": true, "missing": true, "missing_tool": true, "path_tool": true, "readable": true, "unreadable": true, "write": true}, "exit_code": 0, "passed": true, "profile": ":workspace", "role": "implementer", "sandbox": "workspace-write", "script_sha256": "f03bcbc713c2c6745ac0d63709fd52dea74f7ad5596a6f55ad5713eb1536551c"}, {"command_sha256": "83457166c78b9356d5e4b834286426e31a968b318f906c52356c64523a53e419", "cwd_option_matches": true, "event": "item.completed/command_execution", "execution": {"cwd": true, "missing": true, "missing_tool": true, "path_tool": true, "readable": true, "unreadable": true, "write": false}, "exit_code": 0, "passed": true, "profile": ":read-only", "role": "verifier", "sandbox": "read-only", "script_sha256": "f03bcbc713c2c6745ac0d63709fd52dea74f7ad5596a6f55ad5713eb1536551c"}], "runner_sha256": "0bafffa2ebbd5b2b183271da645c07d5bbfc3f43e831a1a346e9127a5d615324", "runner_test_sha256": "aa6ec94680d5be092c835c30c37d8a392ddcffe9c5b38cd1d20f4d04fb4ca033", "schema": 1}
```

A separate failing-first control verifies that a non-BMP character in PATH
survives the shared TOML environment options. It passed after the probe and
role began using the same options. The native receipt covers the observed
fixture operations. The two-case comparison above measures mechanical
launches and setup corrections under deterministic controls.

[PR #378](https://github.com/mortenbroesby/astrograph/pull/378) integrated this
slice as `e79a0550203d95fed05fdb8db7ee1de055fa9068`. The trusted controller
accepted the revised `178cc3122ad1ad71cba70eabe3b80a2283291300` candidate after
independent review, 340 local tests, and all seven hosted checks. Delivery
itself required one verifier rerun and one host-evidence correction after the
first review found native equivalence unverified. The disposable fixture
rerun comparison above measures a different input and does not establish a
production throughput gain.

## 3. P2 — Write scopes and acceptance pins

- [x] Apply consistent file and directory semantics to reservation and submission. Cover both independent sibling paths and overlapping directory claims with linked worktrees.
- [x] Demonstrate that a scheduling-only change permits refreshed submission and that a change to acceptance still blocks it. Document where future contracts should pin acceptance.

### Disposable scope and scheduling replay

Baseline controller: `aa7e1752d5fc326e1f07a3dab42b91f08a25bfdd`.
The `write_scope` tests load that exact Git object's controller for baseline
runs and the working-tree controller for candidate runs. Each uses a fresh
repository and linked worktrees, a frozen synthetic contract, the same paths
and developer commands. No live contract, claim, scheduling document or receipt
is modified. The candidate remains an uncommitted worker result for controller
submission and independent verification. The tested file SHA-256s are:

| File | SHA-256 |
| --- | --- |
| `engineering/runner.py` | `b76e5f4bbb8ae62d0f1d221ea3b22b3fa59452d556752ab24ddc139d59a2e31d` |
| `engineering/runner_test.py` | `8ec1db62eab816fe53f92ed56a9a05e4155828ef230e17ceae58926fd1452f3b` |


| Developer action / control | Pinned baseline | Candidate |
| --- | --- | --- |
| Reserve `src/ui.tsx` beside `src/ui.ts` | Rejected as unavailable | Reserved |
| Reserve `src/ui.ts-extra/nested/` beside `src/ui.ts` | Rejected as unavailable | Reserved |
| Reserve `assets/icons-extra/` beside `assets/icons/` | Eligible | Reserved |
| Equal paths, contained subtrees, file/directory collisions | Rejected | Rejected |
| Plain-submit `result.txt.extra` under `result.txt` | Incorrectly accepted | Rejected |
| Refreshed-submit prefix siblings, file descendants, or a file replacing `reports/` | Rejected | Rejected |
| Refreshed-submit exact `result.txt` and `reports/nested/output` | Accepted | Accepted |
| Refresh after changing only separate scheduling content, narrow acceptance pin | Accepted | Accepted |
| Same scheduling edit when that document is itself pinned | Rejected | Rejected |
| Changed or missing acceptance input, or changed frozen contract | Rejected | Rejected |

Candidate plain submission also accepts the exact file and subtree descendant
and rejects all refreshed-submission negative paths. Reservation tests exercise
`next` and rejected `start` calls without changing claim state, then reserve
all three disjoint siblings concurrently in linked worktrees. A separate
bidirectional matrix checks collision symmetry. Recovery rejects a correction
to an already submitted legacy prefix sibling outside the frozen scope; the
existing full recovery test retains the restriction to submitted paths, owner
receipt and fresh-review requirements. Existing exact-candidate, concurrent
reservation, ancestry and default-tip tests remain unchanged.

Scheduling trials advance main, refresh a scoped candidate and then change or
delete acceptance, or change the contract. Each negative is checked first at
an observed default tip newer than the integration base, then after rebasing
it into the integration base and candidate. Only restoring the frozen inputs
in the disposable fixture permits submission again. No acceptance guard was
relaxed: the narrow pin already works on the baseline. Prospective pin placement
and mutable alignment context are documented in `engineering/controller.md`.

The narrow scheduling case requires no policy reconciliation in either arm.
The broad-pin case still requires at least one owner reconciliation in both
arms; this change cannot retroactively narrow a live claim. The reservation
baseline needs serialization or an approved scope reconciliation to proceed;
the candidate reserves the disjoint paths directly. No verifier was launched
or rerun in these replay arms, so no reduction in verifier reruns is established.
The scripted `revise` and fixture input restorations are negative-test setup,
not measured operator recovery. Existing recovery tests use stubbed owner
receipts; those do not authorize any live recovery.

From the repository root:

```sh
python3 -B -m unittest discover -s engineering -p runner_test.py -k write_scope -v
python3 -B -m unittest discover -s engineering -p runner_test.py -v
PYTHONPATH=.:engineering python3 -B -m unittest discover -s engineering/checks -v
python3 -B -m unittest discover -s tests -v
python3 -B benchmarks/targeted_read.py > /tmp/controller-write-scopes-targeted-read.json
cmp benchmarks/runs/targeted-read.json /tmp/controller-write-scopes-targeted-read.json
python3 -B benchmarks/replay.py benchmarks/runs/targeted-read.json
git diff --check
```

Initial regression checks reproduced both prefix failures before the controller
edit. The first replay harness also exposed two local test issues: rejection
messages were on stderr, and restoring a deleted acceptance fixture required
staging it before commit. Both were corrected. Direct discovery of engineering
checks initially reported two import errors; using the gate's import path as
shown above passed all 10 checks. JCodeMunch tools were unavailable, so code
inspection used targeted native reads. Product discovery passed 292 tests.
The final focused replay passed all 12 tests. The full runner suite passed
all 50 tests, including the unchanged protection tests. The targeted-read
output matched its pinned JSON byte-for-byte, and both replay cases passed.
`git diff --check` passed; only the four contracted paths changed. Logs for this
worker run are `/tmp/controller-write-scopes-{focused,runner,checks,product}.log`.
The clean revision-pinned gate, independent verification, commits and remote
actions remain with the controller.

Assessment: 95% confidence in the intended harness outcome: the agent can now
reserve disjoint prefix siblings and both submission modes enforce the same
frozen ownership. The scheduling result establishes prospective pin discipline,
not a runtime speedup. Git operations and ledgers are real disposable fixtures;
Codex launches and GitHub default-tip responses are deterministic stubs. No
provider cost, elapsed developer time, production concurrency throughput or
frontend answer quality was measured. A similarly named sibling being blocked,
an unowned path being admitted, or an altered immutable input being accepted
would reverse the assessment; the positive and negative replays exercise those
counterexamples. Live GitHub behavior and independent acceptance remain unverified
by this worker.

[PR #380](https://github.com/mortenbroesby/astrograph/pull/380) integrated this
slice as `a3fea9943589f4fdaf43ea186b2bdcb5d4ac14a1`. Independent review and the
trusted verifier accepted candidate `be8c7c81aa1d57739aea0ca3859fa6af81b23b22`;
all seven hosted checks passed. The first clean local gate recorded one
watchdog classification as `unavailable` instead of `timeout`. The watchdog
code was unchanged. Six targeted runs each on the base and candidate
classified the timeout correctly, and the full exact-head rerun passed all
352 tests. The cause of the one local observation remains unknown. No verifier
rerun was required for delivery.

## 4. P2 — Eligibility and resume diagnostics

- [x] Expose the blocking condition, owner, revision and next action for selection, active work, exhaustion and post-merge reconciliation.
- [x] Test that the reported action matches the trusted controller's decision and that reading the diagnosis changes no claim or remote state.

### Read-only diagnosis replay (worker evidence, 2026-12-01)

Base: `3fb7041f0fec0cd5a6115cb4255eeba4b3278ca5`, assigned branch
`harness/controller-read-only-diagnostics`. The worker read the supplied contract,
linked diagnostics acceptance and coordination requirement, existing runner,
controller guide and relevant tests before editing. The initial worktree was
clean at the supplied base. Only the four contracted paths changed. Commits,
remote actions, independent verification and the clean revision-pinned gate
remain with the controller.

The first new test failed on the unchanged runner because `diagnose` was not
an accepted command. The existing `next --base SHA --task unknown` reproduced
the generic rejection. `test_diagnosis_selection_controls` loads the baseline
runner from the exact base Git object into the disposable fixture, then invokes
both baseline and candidate `next` against the same states used by candidate
`diagnose --base SHA --task ID`. Seven negative selections still return
`No eligible approved task.` through baseline `next`; diagnosis distinguishes
same-task ownership, overlapping scope, wrong dependency outcome, unapproved,
integrated, abandoned and unknown tasks. Both positive controls (disjoint file
and satisfied ordinary dependency) remain eligible. The conflicting submitted
claim exposes its actual owner, UUID, base and candidate. Removing the dependency
receipt blocks `start`; a qualifying receipt permits `start`. The live-workspace
fixture also diagnoses explicit conflicts and a missing dependency's owning
session before the corresponding trusted reservations fail.

`test_diagnosis_resume_controls` compares diagnosis with attempt rejection for
present, absent and unrecorded process groups, wrong role phase and exhausted
implementation budget. `test_diagnosis_submitted_controls` covers dirty and
moved candidates, a changed branch, exhausted verifier budget, accepted existing
review despite exhaustion, and an explicitly identified archived claim. Seeded
records are disposable controls, not authorizations or new independent reviews.
An existing concurrency test diagnoses a real held attempt lease without
acquiring it; the corresponding relaunch fails and the original worker remains
running. Process existence is not proof of process identity or progress.

The existing squash-recovery replay now requests diagnosis immediately before
trusted `ready` and `integrate` checks. It submits and verifies two independent
claims, creates real local squash commits, and supplies deterministic GitHub
responses. Diagnosis rejects a moved PR head, wrong CI run association, a newer
failed run, a skipped required job and a receipt for another candidate. A failing
remote executable reports unknown remote state. The restored matching merged PR
and saved ready checkpoint produce `integration-available` with the exact
candidate, review digest, CI URL and merge commit; trusted `integrate` then
records that same delivery. An explicit historical claim diagnoses as integrated
and the now-idle workspace diagnoses as having no active claim.

For every successful diagnosis in these tests, the helper snapshots all file
bytes and directory entries in the disposable repository, linked worktrees and
fixture area before and after the command. This includes claims, locks,
attempt reports, ignored inputs, refs, index, worktree identities and simulated
remote response files. The idle-clone control removes the registry, runs
selection diagnosis from the main checkout and proves no registry or identity
is created. The remote stub accepts only read operations; no live remote is
contacted. Optional Git writes are disabled on the diagnostic command so a
cleanliness read cannot refresh the index.

| Observation | Existing trusted action | Read-only diagnosis |
| --- | --- | --- |
| Seven matched ineligible baseline selections | Generic rejection in all seven | Specific blocker, evidence and next action in all seven |
| Two matched eligible baseline selections | Eligible in both | Available in both |
| Bad merge evidence controls | Rejected | Integration blocked |
| Matching merged candidate after ready checkpoint | Integrates and archives | Recommends integration; changes no state |
| Attempt, claim, Git or remote writes by diagnosis | Not applicable: trusted transitions intentionally write | Zero in snapshot comparisons |
| Verifier launches or reruns caused by selection/diagnosis | Zero | Zero |

No owner intervention was performed in either selection arm. The squash fixture
uses two stubbed verifier launches (one per independent claim), no verifier reruns
and no provider-backed verifier. Adding diagnosis launches neither role and
changes no attempt count. Receipt seeding, process-state injection, remote fixture
restoration and branch/candidate changes are negative-test setup rather than
observed operator recovery. A process with missing evidence still needs
reconciliation and owner-authorized archival; an exhausted rejected review still
needs the owner. An accepted receipt needs a PR number and current remote checks,
not another verifier launch. These trials do not establish fewer production
verifier reruns, human interventions, elapsed-time savings, provider cost, live
GitHub equivalence or improved frontend answer quality.

Commands run from the assigned repository root (logs under
`/tmp/controller-diagnostics-{focused,merge,runner,checks,product}.log`):

```sh
python3 -B -m unittest discover -s engineering -p runner_test.py -k diagnosis_idle -v
python3 -B -m unittest discover -s engineering -p runner_test.py -k diagnosis -v
python3 -B -m unittest discover -s engineering -p runner_test.py -k squash_merge_recovery -v
python3 -B -m unittest discover -s engineering -p runner_test.py -v
PYTHONPATH=.:engineering python3 -B -m unittest discover -s engineering/checks -v
python3 -B -m unittest discover -s tests -v
python3 -B benchmarks/targeted_read.py > /tmp/controller-diagnostics-targeted-read.json
cmp benchmarks/runs/targeted-read.json /tmp/controller-diagnostics-targeted-read.json
python3 -B benchmarks/replay.py benchmarks/runs/targeted-read.json
git diff --check
```

JCodeMunch tools were unavailable; exploration used focused native searches and
source reads. Two new fixture expectations initially failed: after integration
the workspace has no active claim, and a successful implementer attempt should
lead to submission even if no launch budget remains. Those expectations were
corrected without weakening existing checks. A documentation patch initially
missed its prose anchor and was reapplied to the exact paragraph.

The first broad runner run passed 52 of 53 tests and failed the unchanged
watchdog assertion (`unavailable` versus `timeout`). Three sequential focused
runs on each controller then passed 2/3 on the pinned base and 3/3 on the
candidate; the base failure had the same classification mismatch. This
reproduces a pre-existing intermittent problem, not its cause. No watchdog
logic or assertion was changed. The comparative log is
`/tmp/controller-diagnostics-watchdog.log`; the first broad log is retained.
The focused comparison used:

```sh
PYTHONPATH=engineering python3 -B - <<'PY'
import subprocess, unittest
from runner_test import RunnerTest, SOURCE
class BaselineWatchdog(RunnerTest):
    def setUp(self):
        super().setUp()
        original = subprocess.check_output(['git', 'show',
            '3fb7041f0fec0cd5a6115cb4255eeba4b3278ca5:engineering/runner.py'], cwd=SOURCE)
        (self.work / 'engineering/runner.py').write_bytes(original)
        self.call('git', 'add', 'engineering/runner.py')
        self.call('git', 'commit', '-qm', 'pinned baseline watchdog')
        self.base = self.call('git', 'rev-parse', 'HEAD')
method = 'test_watchdog_terminates_over_budget_process'
suite = unittest.TestSuite(cls(method) for _ in range(3)
                          for cls in (BaselineWatchdog, RunnerTest))
result = unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(not result.wasSuccessful())
PY
```

The final sequential runner invocation passed all 54 tests, including the four
diagnosis tests, real held-lease diagnosis, squash-recovery controls and unchanged
watchdog assertion (`/tmp/controller-diagnostics-runner-final.log`). Engineering
checks passed all 10 tests; product discovery passed all 292. The targeted-read
output matched the pinned JSON byte-for-byte, both replay cases passed, and
`git diff --check` passed. The first failing run and the base comparison remain
part of the evidence; the successful rerun does not explain the intermittent
watchdog result. The clean revision-pinned gate, independent verification and
live remote acceptance remain for the controller.

A follow-up replay exercised the trusted `abandon` transition with disposable
owner authorization. It exposed a lookup that only searched the shared
integration archive and a path check that accepted a recreated worktree.
Diagnostics now find the actual workspace archive, retrieve its authorization
receipt, compare workspace identities, and explain detached HEAD as a branch
blocker. The tests exercise rejected and accepted archival authorization and
compare the filesystem snapshot for both diagnoses.

The selector and diagnosis share one eligibility iterator. Reservation stops
at the first eligible task, while diagnosis collects the requested rows.
Candidate reconciliation continues to reuse the existing trusted review and CI
checks.

Assessment: 94% confidence in the intended harness outcome. The developer can
identify the selection blocker and owning candidate, distinguish an unresolved
process from exhausted review capacity, and discover the exact post-merge
reconciliation step from read-only output. Shared selector and integration
validation agree with the disposable positive and negative actions. The material
assumption is that existing trusted review and CI policy defines readiness;
those checks are reused, with their tests preserved. A stale candidate being
recommended for integration, an eligible sibling being reported blocked, or a
diagnosis changing a snapshot would lower confidence; these counterexamples
are explicitly checked. Live GitHub behavior, independent acceptance and the
cause of intermittent watchdog classification remain open. No human-effort or
frontend quality improvement is inferred from this mechanical harness trial.

### Exact-candidate review correction (worker evidence, 2026-12-01)

Correction scope: supplied `controller-read-only-diagnostics` contract, reference
base `3fb7041f0fec0cd5a6115cb4255eeba4b3278ca5`; assigned checkout initially clean
at `f088a13e360a4af0ee9cec808f18a946e650af50`. Only the four contracted paths
were edited. The worker inspected the existing implementation and linked
acceptance/spec before changing it; no claim transition, commit, remote action
or independent verifier was run against the real repository.

Failing examples on the unchanged runner: the extended legacy migration test
reported `no-claim` for a present idle v1 registry instead of migration guidance;
the removed-workspace abandonment test still reported unconditional
`owner-authorized reissue-review`. Both focused tests failed on those assertions.
The correction distinguishes absent storage (no allocation), idle v1 storage
(`legacy-migration-required`, action `migrate`), and active v1 storage (finish
through the installed legacy controller). Abandoned selection and claim output
now recommends archive inspection or another task without promising reissue.

The developer action replay compares plain and selection diagnosis immediately
with real `next`, `start` and `migrate`: active legacy claims reject all three;
idle legacy claims reject next/start and accept migration after the existing
lease-fencing negative control. Existing receipt preservation and repeated
migration controls remain. Every diagnosis uses the filesystem snapshot helper,
covering claims, attempts, locks, refs, index, worktree files and idle storage.
The new original-workspace abandonment replay archives an unsubmitted claim
with no attempts, diagnoses its archive and selection row, observes trusted next
reject that task, and observes real `reissue-review` reject specifically for
missing archived submitted-candidate/verifier history. Existing positive
owner-pinned recovery and scope-negative controls remain unchanged.

Focused commands (repository root; Python `-B`; same uncommitted runner changes):

```sh
python3 -B -m unittest discover -s engineering -p runner_test.py -k legacy_migration -v
python3 -B -m unittest discover -s engineering -p runner_test.py -k removed_workspace -v
python3 -B -m unittest discover -s engineering -p runner_test.py -k abandoned_unsubmitted -v
python3 -B -m unittest discover -s engineering -p runner_test.py -k archived_candidate -v
python3 -B -m unittest discover -s engineering -p runner_test.py -k write_scope_recovery -v
python3 -B -m unittest discover -s engineering -p runner_test.py -k abandonment_requires -v
python3 -B -m unittest discover -s engineering -p runner_test.py -k squash_merge_recovery -v
python3 -B -m unittest discover -s engineering -p runner_test.py -k recovery_resources -v
```

All eight focused tests passed. Actual friction: the first real reissue assertion
in the recreated-workspace fixture reached `No claim in this workspace` before
candidate validation. The worker retained that workspace-identity scenario and
added the original-workspace replay to reach the intended rejection. The initial
two failures and this fixture failure were corrected without weakening existing
controls. No broad suite or full exact-head gate was run for this correction.

Comparative operator cost: diagnosis adds zero state transitions, operator
interventions or verifier launches/reruns. The migration replay still requires
the simulated legacy owner to finish (fixture changes phase to idle), release
the simulated held lease, and explicitly run migrate. The new abandonment replay
uses one simulated owner archival authorization; diagnosis cannot replace it.
Existing recovery tests launch only their existing disposable fake workers;
no provider-backed verifier or independent review was launched. GitHub responses
are disposable stubs; live remote immutability or readiness is not measured.

Assessment: 96% confidence for this narrow correction. Observed guidance now
matches the trusted migration and unsubmitted-archive checks while snapshots
remain equal. Archive inspection and owner-controlled legacy completion remain
necessary fallbacks. A present idle v1 state recommending start, or an archive
without candidate/history recommending reissue, would lower confidence; these
are the regression assertions. This is a mechanical action replay, with no
measurement of human time or frontend tracing quality. Full exact-head checks,
independent review, commits and remote integration remain with the controller.

## 5. Delivery evidence

- [x] Compare the before-and-after fixtures for verifier reruns, launches and operator interventions. Reconcile results with the guardrails and archive after the accepted slices integrate.

The first submitted diagnostics candidate passed the hosted engineering
workflow. Its local gate reported the existing watchdog classification failure.
An instrumented disposable replay of the controller from main reproduced two
failures in ten runs. After the wait deadline, the supervisor's process-group
signal raised a permission error, which the existing error handler recorded as
`unavailable`. This trace identifies the observed failure site. It does not
establish why the host sometimes refused the signal. Timeout and signal policy
were unchanged in the diagnostics candidate.

### Integrated diagnostics

[PR #383](https://github.com/mortenbroesby/astrograph/pull/383) merged as
`484d84d03df46205f080d793e6de3d0ff2464209` and the trusted controller recorded
its delivery. Independent review and the native verifier accepted exact
candidate `a18e0f1703150933b128ecbf8a50752602cdc47c`.
The native review receipt is
`cc819eb2e0fed7df1a91dfcbf801a2b249166ca6c6280c75cd6f3f50ab61d28b`.
All 357 local tests and all seven reported GitHub checks passed on that
candidate. [Hosted engineering run](https://github.com/mortenbroesby/astrograph/actions/runs/46646927115).

The reviewed installation from the merge commit diagnosed the integrated
task by selection and the historical claim by UUID. Both returned the
exact controller ledger receipt. Byte hashes for the shared registry,
task workspace state and archived receipt were identical before and after
both calls. The independent disposable control also compared a changed review
receipt with the same candidate and rejected it in diagnosis and trusted
integration. The archived live claim has two implementation attempts,
one accepted native review, and one recorded candidate revision. The
first independent review required the legacy registry and abandoned
claim guidance fixes. The repeat independent review accepted the
correction. The native verifier needed no rerun.

### Matched fixture comparison

| Slice | Before | Delivered behavior | Verifier use and operator actions |
| --- | --- | --- | --- |
| Qualification stop | Coupled acceptance rejected the observed required stop. The cost comparison was ineligible. | Independently verified stopped qualification integrates. The measured comparison stays ineligible. A qualified control unlocks it, and an unsupported savings claim is rejected. | One fixture verifier launch per arm, with zero reruns. The baseline required at least one policy reconciliation. The reviewed split required no further reconciliation. |
| Worker preflight | Two launches with missing setup. Four charged attempts through both corrected launches. | Both setup failures are reported before launch. The two corrected launches are charged, and a substantive review failure still uses budget. | One fixture verifier rerun falls to zero. The same two setup corrections are needed. Live delivery required a verifier rerun to supply stronger native-sandbox proof. |
| Write scope and pins | Two disjoint path reservations were blocked by shared prefixes. Plain submission admitted an unowned sibling. | Disjoint scopes can proceed concurrently. Real path conflicts and out-of-scope diffs remain blocked. An unrelated scheduling edit can advance independently of a narrow acceptance pin. | Zero fixture verifier launches or reruns in both arms. Serialization or scope reconciliation was needed in the baseline. A changed broad pin still requires owner reconciliation in both arms. |
| Read-only diagnostics | Seven matched ineligible states returned one generic rejection. The idle selector created registry paths. | All seven states identify a specific reason. Available controls preserve selection, and diagnostics made zero observed changes to claim, attempt, Git and mock remote state. Exact integration guidance matched the trusted ledger. | Zero launches or reruns from diagnosis. The squash fixture used two stub verifications, one per claim, with zero reruns. Correcting staged evidence and branch states was fixture setup. |

The comparisons count commands through the same fixture inputs. The operator column
counts the reconciliation or setup action the replay requires. Production
operator time, provider cost, and throughput remain unmeasured.

### Implementation complexity

Selection now stops on the first eligible task while both callers use the same
eligibility rules. Diagnostics reuse the trusted review and CI evidence and
store no independent readiness state. Two separate existing issues have
simplification potential. The shared controller carries a historical benchmark
file list that can be specified by the reviewed benchmark. The ready event
started a second engineering workflow with the same candidate SHA in observed
runs. Reusing verified results would require the same candidate, base, and
policy inputs.

### Recorded delivery effort

These counts come from the archived controller attempts for the four
implementation contracts. Independent agent reviews sit outside the
native attempt count.

| Delivery | Implementer launches | Native verifier launches | Native verifier reruns | Recorded candidate revisions |
| --- | ---: | ---: | ---: | ---: |
| Qualification outcomes | 2 | 1 | 0 | 1 |
| Worker preflight | 2 | 2 | 1 | 1 |
| Write scope and pins | 1 | 1 | 0 | 0 |
| Read-only diagnostics | 2 | 1 | 0 | 1 |

The worker preflight rerun followed an evidence gap in the first native
review. Diagnostics required an independent rereview after two incorrect
next actions. The live catalogue claim remained separately owned during
diagnostics integration. Exact-candidate CI, accepted review receipts,
claim exclusivity, retained attempts and owner-authorized recovery remained
enforced. The fixture comparisons above provide the evidence for changes
in required operator actions. This delivery had no production comparison
cohort.
