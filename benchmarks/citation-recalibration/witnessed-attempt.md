# Witnessed successor implementer attempt — 2026-11-30

Outcome: exercise successor evidence gates using synthetic fixtures, then leave
the live prospective evaluation to the controller. Done for this bounded local
attempt means a red/green provenance example, a reconstructable synthetic chain,
negative controls, and an explicit handoff. The full contract remains incomplete:
no independently authenticated source-grade agreement was measured.

## Starting evidence

- Assigned worktree: `/Users/macbook/personal/astrograph.worktrees/witnessed-citation-recalibration`.
- HEAD/base: `f696d3d76a0059a80428e175c10a3f19aaee380f`, branch
  `evaluation/witnessed-citation-recalibration` throughout; no commits made.
- Starting status contained only the restored, untracked benchmark preparation
  and `tests/test_citation_recalibration.py`. Inspected these before editing.
  The inherited `attempt.md` records the predecessor at `d498a3c2`; it is historical,
  not evidence that the successor had already run. Local history identifies #362
  as the successor design change. No historical private cases were opened.
- Read the supplied contract, all three linked specs, task checklist, backlog,
  repository-work and engineering-task/JCodeMunch instructions, controller evidence
  format, clean-room guidance and `target/replay-review/local-inputs.md`.
  That controller handoff explicitly requests synthetic successor gates and
  reserves real generation, readers and publication for later controller work.
- No Rust source, source-retrieval implementation or indexing behavior changed;
  Rust ownership/source-identity skills and Rust builds were not applicable.
- No controller transitions, Git writes, remote calls, model dispatches or
  independent verification. Remote overlap/ownership checks remain controller work.
  Local preparation was reused rather than starting another task or checkout.

## Failing example and scoped change

Baseline: 18 existing recalibration tests passed. Added a synthetic example with
an externally matched protocol receipt but no generation-start evidence. The
19-test run failed with `ValueError not raised`: the generator created its packet
directory. This reproduces the missing successor gate without real study cases.

The generator now requires an externally retrieved start commitment binding a
fresh witness challenge, pinned input digests, exact command/cwd/output, distinct
operator/witness identities and challenge history. It exclusively reserves the
output directory before construction. Selection, IDs and both ordered plaintext
inputs depend on the challenge. Replay checks retained independent generation
observation bytes and strict external start/packet bounds.

Added the shared dispatch-start commitment, launch/completion observations tied
to the actual session/request/output and independently retained witness bytes,
strict seal ordering, both-successful-seals comparison gating and failure retention.
One invalid/absent first response can be sealed and replaced once with byte-identical
input/model/client/command in a new session. Valid verdicts cannot be replaced;
a second failure stops. The maximal synthetic run has eleven receipts. Reported
failed attempts and citation-control fractions retain their denominators.

The native decoder reads the retained request and completion payloads referenced
by the actual trace. It pins the whole model-visible wrapper and inference
settings, rejects unknown schemas, prior responses, tools (including nested tool
advertisements), extra turns/inferences and altered session bindings, and checks
exact final output text. Raw trace/request/completion byte digests are sealed
indirectly through dispatch records. Duplicate JSON fields are rejected. Only
known routing/message metadata are omitted from the model-visible projection;
raw bytes are retained for independent reconstruction. A witnessed absent output
can retain the launch-only trace, but that trace alone cannot establish failure.

Existing test methods and their acceptance assertions remain; their synthetic
fixture now supplies successor evidence. Historical tests, scorer, panels, corpus
input and rubric bytes were not modified. No requirement was removed or relaxed.

## Alignment exercise and actual friction

The developer action is reconstructing source grades from the exact sealed inputs
and retained outputs, then challenging the evidence rather than trusting a planned
prompt. The synthetic 24-record token corpus reconstructs both native requests and
completions, preserves three cases per primary type and both individual grades,
and computes denominators. An added whitespace byte in a raw native request is
rejected even when its decoded meaning is unchanged. Changed prompts/keys/outputs,
missing/altered/late receipts, missing witness bytes, leaked wrapper context,
shared sessions, pre-existing output, reused challenges, shifted/fabricated and
out-of-view citations, and ambiguous receipt ties are rejected at their gates.
The missing-second-seal control still stops before parsing successful verdicts
or invoking the scorer. Synthetic grades are fixture votes, not blinded judgments.

The consequential assumption challenged was that the controller's retained native
preflight established a tool-free request. Inspected only the benign preflight at
`/tmp/astro-calibration-dispatch.3QD6Wf`, as directed by the local handoff. Its
request omits top-level tools but contains **two model-visible `additional_tools`
namespaces** (orchestration and collaboration). The new decoder rejects it with
`native tools enabled`. The earlier preflight's top-level-only check was inadequate.
This observation lowers confidence in that proposed route; no live reader was run.

Retained private artifact identities (not independently fetched or timestamped
by this implementer):

- Trace SHA-256: `34e02e1a434f723f7b266423f6758f6d0c9e0f38d509783172cca2ceffe15874`.
- Outbound request SHA-256: `5126df7acf15d7488042b898c836580aea1c87c98b0e141dc91c6842b24c167f`.

Reproduce the observed preflight rejection without dispatching anything:

```sh
python3 -B - <<'CHECK'
import importlib.util, json
from pathlib import Path
spec = importlib.util.spec_from_file_location('study', 'benchmarks/citation-recalibration/study.py')
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)
root = next(Path('/tmp/astro-calibration-dispatch.3QD6Wf/trace').rglob('trace.jsonl')).parent
events = [json.loads(line) for line in (root/'trace.jsonl').read_bytes().splitlines()]
launch = next(e for e in events if e['payload']['type'] == 'inference_started')
request = json.loads((root/launch['payload']['request_payload']['path']).read_bytes())
print('Top-level tools:', len(request.get('tools', [])))
print('Model-visible additional_tools namespaces:', sum(len(r.get('tools', [])) for r in request['input'] if r['type'] == 'additional_tools'))
try:
    study.native_view(request)
except ValueError as exc:
    print('Retained benign native preflight: STOP:', exc)
else:
    raise SystemExit('Unexpected acceptance of advertised tools')
CHECK
```

Observed exit 0: top-level 0, nested namespaces 2, expected STOP. An initial
inspection called the decoder outside the exception handler and exited 1 with
the same rejection. The synthetic nested-tools control preserves a public,
reproducible negative example if the private preflight is later removed.

JCodeMunch tools were unavailable; the restored files were untracked/unindexed,
so used bounded native reads/searches of known paths. No tooling was installed.
During fixture migration macOS temporary-path aliases (`/var` versus resolved
`/private/var`) caused a command/output binding mismatch. Recording the resolved
absolute fixture path fixed it. An old test expecting the external fetch error
needed the newly mandatory start evidence to reach that same negative check;
its external-byte assertion remains intact. These were test setup corrections,
not relaxed production checks.

## Commands and results

All commands ran from the assigned repository root on the base plus scoped
uncommitted files. No process remains running.

| Command | Observed result |
| --- | --- |
| `python3 -B -m unittest discover -s tests -p test_citation_recalibration.py` (baseline) | exit 0; 18 inherited tests passed |
| Same command after protocol-only generation control | exit 1; 19 tests, one expected failure (`ValueError not raised`) |
| Same command, final candidate | exit 0; 46 tests passed; synthetic evidence only |
| `python3 -B -m unittest discover -s tests -p test_scoped_abstention.py` | exit 0; 10 existing tests passed |
| `python3 -B -m unittest discover -s tests -p test_citation_replay.py` | exit 0; 13 existing tests passed |
| Preflight inspection above | exit 0; retained actual request rejected for nested tools |
| Missing-protocol CLI command below | exit 1; STOP before reading cases or creating output |
| `git diff --check` | exit 0; tracked edits have no whitespace errors |
| `python3 -B -` static audit (AST, new-file whitespace, test-method preservation, inventory, scorer digest, refused directory, write scope) | exit 0; all assertions passed |

The actual missing-protocol CLI command was:

```sh
python3 -B benchmarks/citation-recalibration/study.py generate \
 /private/tmp/unused-protocol.json /private/tmp/missing-witnessed-calibration-receipt.json \
 /private/tmp/unused-exclusions.json /private/tmp/must-not-generate-witnessed-calibration \
 --start /private/tmp/unused-generation-start.json \
 --start-receipt /private/tmp/unused-start-receipt.json \
 --challenge-history /private/tmp/unused-history.json
```

It reported `STOP: missing protocol receipt; packet generation stopped`.
A consistent synthetic replay still exits **2**, with explicit independent-event
and challenge-inventory gaps. No local record or arbitrary HTTPS URL can make this
checker certify the study. Tests patch preparation for their synthetic bundle;
a separate existing test exercises committed-byte pinning. The worker cannot
freeze the future generator commit because Git operations belong to the controller.

Final static audit parsed both Python files, checked whitespace and final newlines
on every scoped file, compared test methods with the inherited `e55ea831` version
(all 18 preserved; 46 now present), read only the source-bank inventory (24 distinct
records), verified the unchanged frozen-scorer digest, confirmed the refused CLI
output directory is absent, and checked every Git status path against the four
write roots. It did not construct real study cases. Git status contained only the
authorized benchmark directory, test, task-checklist note and backlog note.

## Controller handoff and measurement limits

The next action belongs to the controller: independently inspect this scoped
candidate, establish an actually tool-free recorder and neutral frozen wrapper,
and commit the generator before preregistration. The retained native preflight
cannot be reused as a successful isolation check. Stop if that route cannot
supply the complete model-visible wrapper and independent launch/completion evidence.
The fallback is a different independently witnessed tool-free recorder, not a
relaxed guard or a model self-report.

Then freeze the protocol with a real #299 receipt, have a separate witness choose
a fresh challenge and observe generation, retain the witness's own invocation
and attestation, seal packet/key/both ordered inputs, and obtain shared dispatch
start, per-attempt observations and seals. Authenticate all identities/events and
receipts independently, compare the frozen scorer with both blinded readers,
publish recomputable counts and disputes on #299, and obtain independent review.
No external receipt, real private generation run, reader dispatch, agreement/error
measurement, publication or independent verification was produced here. All full
study acceptance tasks remain unchecked and #225 stays gated.

Material assumptions: the lexical duplicate rule plus independently checked
inventory will establish freshness; the fictional source sample is adequate;
a pinned native wrapper can be made tool-free; witness identities and actual
events can be authenticated. None is established by synthetic consistency tests.
The sample is designed and small, not a production error-rate estimate. These
checks cannot establish cost per grounded client answer or justify grader adoption.

Confidence that this candidate alone delivers the full developer outcome:
**0%**, because the required real study has not run. Confidence in local mechanical
gates: **85%**, based on reconstruction and negative controls. The strongest
counterexample is a fully fabricated but internally consistent witness/session
bundle: it still yields only a consistency report and exit 2. A zero exit or a
claim of calibration certification for it would invalidate this assessment.
