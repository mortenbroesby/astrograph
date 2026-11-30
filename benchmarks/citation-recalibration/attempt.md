# Implementer attempt — 2026-11-30

Outcome: prepare the prospective generator and fail-closed consistency checks
without generating the study packet. Definition of done for the full contract
remains the externally frozen, independently authenticated two-reader study.
That outcome is **not achieved** by this preparation.

## Starting evidence and scope

- Worktree: `/Users/macbook/personal/astrograph.worktrees/recalibrate-citation-grading`.
- Base/HEAD: `d498a3c29e5c950d700ad9424a90d8bbb1ad3406`; branch
  `evaluation/recalibrate-citation-grading`; initially clean.
- Existing local controller record: workspace `c24231e9fd624d3597202cc38255b1e3`,
  claim `b2ce8f433bc1417ea29fdba44d61e722`, phase `implementing`, matching base,
  scope and worktree. This worker did not alter controller state or create a claim.
- Read the supplied contract, all three linked specs, task checklist, backlog #299,
  repository-work instructions, engineering-task/JCodeMunch routing skills,
  controller evidence instructions, and local `target/replay-review/local-inputs.md`.
- Inspected relevant local history and the published historical README/replay at
  `6233af14`. The historical scorer remains byte-identical to the pinned digest.
  Did not open the archived private packet. Did not fetch live PR/issue state;
  overlap and remote reconciliation remain controller work.
- No Rust, retrieval or indexing implementation changed. Rust ownership/source
  correctness checks are not applicable to this Python evaluation preparation.
- All repository edits are in the four authorized write roots. No commits,
  remote actions, live reader dispatches or independent verification were performed.

## Failing example and implementation

The first focused run failed importing the absent recalibration implementation.
There was no replacement packet directory or executable replacement gate at the
base. The prior public historical record explicitly left chronology/blinding
unverified; this worker did not reproduce or reinterpret the historical grades.

Added the original source bank, frozen-rubric preparation, deterministic private
packet generator, externally fetched commitment checks, exact prompt reconstruction,
request/byte/isolation consistency checks, both-output-seal gating, and agreement
counts preserving disputes and abstentions. Used the existing frozen scorer rather
than inventing a replacement. No new dependency was introduced.

A subsequent synthetic reconstruction test failed because shuffling mutated the
list returned by the test loader; repeated construction using that same list
changed the order. Copying the list before selection fixed it. The disk loader
normally returns a new list; the observed failure was in the reusable-input test,
not an observed live packet failure.

The alignment exercise was the developer action of reconstructing source grades
from sealed exact reader inputs and outputs, then challenging the evidence. A
separate synthetic 24-record token corpus (not `source-bank.json`) reconstructs
identical ordered bytes and report denominators. Altered inputs/keys/outputs,
missing seals, late generation/dispatch chronology, changed remote records,
leaked request context, shared sessions, shifted/fabricated and out-of-view
citations are rejected at their respective checks. The missing-second-seal
control supplies a malformed first output: it still stops for the missing seal
before parsing that output or calling the scorer.

This improves the ability to test the provenance gate and prospective procedure.
It does **not** make independently verified source grades available for grounded
client measurements yet. The required fallback remains: stop and defer the study
to the controller until externally retrievable generation/dispatch evidence and
all receipts exist. Historical grades remain historical; #225 is still gated.

## Commands and observed results

All commands ran from the worktree root on the base plus the scoped uncommitted
candidate. No command remains running.

| Command | Result |
| --- | --- |
| `python3 -B -m unittest discover -s tests -p test_citation_recalibration.py` (first run) | exit 1; absent `study.py`, before implementation |
| Same command, extended reconstruction controls | red: 5 failures, 1 error in 19 tests; mutable fixture ordering identified |
| Same command, final candidate | exit 0; 18 tests passed; synthetic controls only |
| `python3 -B -m unittest discover -s tests -p test_scoped_abstention.py` | exit 0; 10 existing tests passed |
| `python3 -B -m unittest discover -s tests -p test_citation_replay.py` | exit 0; 13 existing tests passed |
| `python3 -B benchmarks/citation-recalibration/study.py generate /private/tmp/unused-protocol.json /private/tmp/missing-calibration-protocol-receipt.json /private/tmp/unused-exclusions.json /private/tmp/must-not-generate-calibration` | exit 1; `STOP: missing protocol receipt; packet generation stopped`; no output directory created |
| `git diff --check` | exit 0; no whitespace errors |

A read-only Python check also parsed both new Python files with `ast.parse`,
checked whitespace on all new files, validated the 24-entry corpus-input inventory
and three lines per source, checked the exact preparation-file inventory, and
confirmed the refused generation left no output directory. It passed. Final Git
status lists only the authorized benchmark directory, new test, task checklist
and #299 backlog entry. Existing tests and acceptance criteria are unchanged.

The synthetic CLI test also confirms that even a consistent bundle exits **2**,
with an explicit independent-event-authentication gap. This is intentionally not
a passing study result. The synthetic transport is injected; no network or
external timestamps are being claimed. Tests mock revision preparation for the
synthetic chain, and separately exercise committed-byte pin validation with a
synthetic Git reader. They cannot establish the future candidate commit identity.

## Friction and remaining work

JCodeMunch tools were not exposed in this worker session; used bounded native
searches and direct reads of known paths. No tooling was installed. Existing
controller ownership was inspected locally; remote state is intentionally deferred.

There is no external protocol receipt, complete private exclusion inventory,
authenticated platform generation run, or authenticated tool-free reader recorder
available to this attempt. These are provenance prerequisites, not evidence that
an external service failed. The implementation therefore did not generate the
24 study cases, publish commitments, or invoke real readers/scorer comparison.

The recorder remains to be implemented/selected and independently exercised.
An HTTPS URL plus local JSON cannot authenticate its event. The current replay
checks successful first attempts only; retention, sealing and the single allowed
replacement of an invalid attempt remain to be implemented **before freeze**.
The protocol's declared replacement limit must not be mistaken for retry support.

The actual source-bank selection/exclusion run is deliberately unexercised before
freeze. The independent reviewer must examine sample adequacy and exclusion
completeness, then the controller must pin the final generator commit and Python
version, collect the first receipt, generate once on an inspectable platform,
freeze packet/key/inputs, dispatch and seal every exact output, authorize comparison,
reconstruct platform events, publish/replay counts on #299, and obtain independent
verification. Cancel/recommit if inputs change; do not silently relax exclusions.
No protected acceptance criterion or existing test was removed or weakened.

## Assessment

Confidence: **85% in the preparation's mechanical behavior**, based on the red/green
reconstruction and negative controls plus the unchanged historical scorer tests.
The full developer outcome is incomplete: no live calibration agreement or error
rate has been measured, so this is not evidence to proceed with #225 or adopt a
grader. The lexical duplicate threshold and adequacy of the fictional manual
sample remain assumptions for independent review. Production software citation
behavior could differ substantially.

The most consequential assumption challenged was that matching hashes and declared
isolated sessions prove actual transmission. The synthetic bundle can contain
entirely invented platform events and still satisfy local consistency. The test
confirms it remains explicitly unverified and the CLI exits 2. A zero exit or a
claim of study certification for that bundle would reverse this assessment.
The controller owns the next action: complete recorder/retry preparation and review
the preregistration before obtaining the first external receipt.
