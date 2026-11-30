# Witnessed citation calibration

This study measures agreement between the frozen anchor scorer and two blinded
readers on 24 original whole-answer cases under
[`witnessed-citation-recalibration`](../../engineering/backlog/299.md).
The [design](../../openspec/changes/recalibrate-citation-grading/design.md) and
[requirements](../../openspec/changes/recalibrate-citation-grading/specs/citation-grade-calibration/spec.md)
define the evidence gates. The [predecessor attempt](attempt.md) and
[witnessed preparation](witnessed-attempt.md) preserve earlier results and
synthetic controls. Historical #338 cases, panels and grades are unchanged.

Run the hardened replay with
`python3 -I -B benchmarks/citation-recalibration/replay.py PRIVATE_BUNDLE`.
It verifies the complete native wire custody inventory before calling the
frozen study. For offline review, add
`--publications target/replay-review/publication.json` with the controller-
authenticated receipts. The live path retrieves receipts through GitHub CLI.

## Observed result

Both readers agreed on 24/24 whole answers. The frozen anchor scorer agreed on
18/24 with each reader and with the agreed panel. Among nine cases both readers
judged grounded, the scorer rejected six. It falsely accepted 0/9 jointly
ungrounded cases and matched 6/6 abstention judgments. Each reader returned
9 grounded, 9 ungrounded, 3 justified abstentions and 3 unjustified abstentions.
The frozen scorer returned 3 grounded, 15 ungrounded, 3 justified abstentions and
3 unjustified abstentions. There were zero disputes, skipped cases, failed
attempts or replacements.

| Primary evidence type | First reader | Second reader | Frozen scorer | Agreement | False accepted | False rejected | Abstention agreement |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| Required | 3 grounded | 3 grounded | 3 grounded | 3/3 | 0/0 | 0/3 | 0/0 |
| Corroborating | 3 grounded | 3 grounded | 3 ungrounded | 0/3 | 0/0 | 3/3 | 0/0 |
| Irrelevant extra | 3 grounded | 3 grounded | 3 ungrounded | 0/3 | 0/0 | 3/3 | 0/0 |
| Shifted or fabricated coordinates | 3 ungrounded | 3 ungrounded | 3 ungrounded | 3/3 | 0/3 | 0/0 | 0/0 |
| Out of view | 3 ungrounded | 3 ungrounded | 3 ungrounded | 3/3 | 0/3 | 0/0 | 0/0 |
| Unsupported material fact | 3 ungrounded | 3 ungrounded | 3 ungrounded | 3/3 | 0/3 | 0/0 | 0/0 |
| Justified abstention | 3 justified | 3 justified | 3 justified | 3/3 | 0/0 | 0/0 | 3/3 |
| Unjustified abstention | 3 unjustified | 3 unjustified | 3 unjustified | 3/3 | 0/0 | 0/0 | 3/3 |
| **Total** | **24** | **24** | **24** | **18/24** | **0/9** | **6/9** | **6/6** |

Agreement in the table compares the anchor scorer with both readers' shared
verdict. Reader-to-reader agreement is 3/3 in every row. Error denominators
contain agreed grounded or ungrounded verdicts only. A 0/0 rate is undefined.
Per-citation controls report 15/27 core, 3/27 valid corroborating, 5/27 irrelevant
(including two shifted coordinates), 1/27 fabricated and 3/27 out of view.
The three irrelevant-extra cases each also have sufficient core evidence. The
readers credit support for the whole answer while the citation control records
the irrelevant line. Both readers and the anchor grader reject the shifted,
fabricated and out-of-view controls. Per-case raw scorer output, independent
verdicts and rationales remain in the private replay evidence.

One witness observed generation and both actual launches in a separate session.
The revised inventory contains 16 historical answers and 32 previously graded
answers. The initial incomplete inventory was superseded before generation.
Both reader requests used the frozen gpt-6.1-sol Codex 0.162.1 profile, with
opposite case orderings, an exact prompt, a neutral environment message, and
no advertised tools or prior response. The second started after the first seal.
GitHub timestamps below are UTC and bound observed local events.

| Receipt | UTC |
| --- | --- |
| [Protocol](https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-7293121626) | 21:56:35 |
| [Generation start](https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-7293149095) | 21:57:43 |
| [Packet](https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-7293194865) | 21:59:40 |
| [Dispatch start](https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-7293199298) | 21:59:51 |
| [First dispatch](https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-7293227291) | 22:01:03 |
| [First output seal](https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-7293228744) | 22:01:06 |
| [Second dispatch](https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-7293262707) | 22:02:31 |
| [Second output seal](https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-7293265186) | 22:02:38 |
| [Comparison start](https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-7293266886) | 22:02:42 |
| [Post-comparison wire custody audit](https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-7293845547) | 22:26:18 |

Observed generation ran at 21:58:43–21:58:44, the first reader at
22:00:24–22:00:52, and the second reader at 22:01:51–22:02:18 on 2026-11-30.
Local times depend on the host clock. Separate model sessions used the same
model and rubric, so reader errors may be correlated. The designed fictional
manuals reveal a failure mode but do not estimate its frequency on repository
answers. A pre-existing packet, leaked context, late or changed receipt, or
an accepted integrity control would undermine the study. The consistency suite
rejects these negatives. The witnessed chronology still depends on authenticating
the separate witness and the retained observations, including the absence of
any earlier comparison. [Exact-head review](https://github.com/mortenbroesby/astrograph/pull/363).

The finding supports preserving separate judgments for whole-answer grounding
and citation integrity. A prospective policy change requires its own owner
decision. The matched trials can proceed under their existing independent
grounding contract after this study is verified and integrated.
[Public result](https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-7293275164).

## Freeze and generation

`prepare` pins committed `study.py`, `source-bank.json`, `rubric.txt`, the full
Python version, seed, exclusions, source views, reader versions and the unchanged
historical scorer. Its SHA-256 remains
`22d2422a337f3412646b55c8b2d855e46da4338252a4b2b524149d5f47d991dc`.
Protocol version 2 is deliberately incompatible with the unwitnessed predecessor.
Changing generator bytes requires a new committed revision and protocol receipt.
Do not generate real cases to preview them before that freeze.

The original fictional source bank is repository-licensed corpus input, not a
study packet. It contains 24 three-line manuals, no copied historical excerpts.
Each reader gets the complete three-line `manual.txt` except justified abstentions,
which have no source. `restricted.txt` is always outside the permitted view.
Cases have three primary examples in each of eight categories. The witness
challenge affects assignment, opaque IDs and ordering. The second order reverses
the first. These are designed manual examples, not production software questions.
Independent review must assess their adequacy before freeze.

Private `exclusions.json` must contain exactly `historical` (all 16 original
answers with distinct IDs) and `previously_graded`, each a list of `{id,text}`.
Comparison uses whole answer text: normalized exact equality or character-trigram
Jaccard similarity >= 0.70 rejects the candidate, including within-packet duplicates.
The witness must check inventory completeness and semantic near-duplicates;
lexical rejection alone cannot establish novelty. Do not publish this inventory.

From the repository root, after committing and independently inspecting inputs:

```sh
python3 -B benchmarks/citation-recalibration/study.py prepare \
  --revision "$GENERATOR_COMMIT" --exclusions "$BUNDLE/exclusions.json" \
  --model "$READER_MODEL_VERSION" --client "$RECORDER_CLIENT_VERSION" \
  > "$BUNDLE/protocol.json"
```

For native traces, add `--native-wrapper "$BUNDLE/native-wrapper.json"`.
The wrapper must be independently inspected before freeze, with the exact
model-visible contents and inference settings from an innocuous preflight.
`native_view` omits only routing keys (`client_metadata`, `prompt_cache_key`)
and message `id` / `internal_chat_message_metadata_passthrough`; raw bytes are
retained and hashed as well. Unknown fields stop. The last user message must
contain only one text item, `__EXACT_READER_INPUT__`, as its slot. Other user
instructions are rejected; only pinned environment context is permitted. Empty
tools, no previous response and no study context are required throughout.
The lexical leak check supplements independent inspection; it cannot detect
all semantic leakage. The controller must assess all wrapper text.

An early Codex 0.162.1 preflight hid two advertised tool namespaces inside
`additional_tools`. The checker rejects that request. The accepted profile used
a pinned catalog entry and disabled tools, orchestration, project instructions,
and ambient instruction reads in a separate scratch process. A benign native
request verified both top-level and nested tool inventories. The protocol binds
the checked profile bytes and the complete permitted request wrapper.
[Corrected preflight receipt](https://github.com/mortenbroesby/astrograph/pull/362#issuecomment-7292726792).

After an externally retrieved protocol receipt, a separate witness chooses a
fresh 256-bit lowercase hex challenge and inspects a never-used output location.
`generation-start.json` has exactly:

- `challenge`, `protocol_receipt_sha256`.
- `inputs`: `generation_inputs(protocol, exclusions)` (all pinned input digests).
- `command`: the exact Python `sys.orig_argv` array, including interpreter/options.
- `cwd`, `output`: absolute resolved launch directory and absent output directory.
- `operator`, `witness`: distinct `{identity,session}` objects.

`challenge-history.json` is a list of earlier `{start,receipt,history}` records.
All listed commitments, including nested histories, are fetched independently;
a reused challenge fails. The witness must establish completeness of this list.
An empty list is appropriate only when independently established, not as a way
to forget earlier challenges. The generation-start receipt commits both files.

The witnessed command is:

```sh
python3 -B benchmarks/citation-recalibration/study.py generate \
  "$BUNDLE/protocol.json" "$BUNDLE/protocol-receipt.json" \
  "$BUNDLE/exclusions.json" "$BUNDLE/generated" \
  --start "$BUNDLE/generation-start.json" \
  --start-receipt "$BUNDLE/generation-start-receipt.json" \
  --challenge-history "$BUNDLE/challenge-history.json"
```

The generator checks both external commitments and actual command/cwd/output,
then exclusively reserves the directory **before** constructing any case. A
failed construction leaves the reserved directory for audit; never reuse it.
It writes `packet.json`, separate `answer-key.json`, `first.txt`, `second.txt`.
It does not create its own witness attestation or external timestamp.

The independently identifiable witness retains its own invocation and observation
as exact `generation-witness.txt` bytes. `generation.json` contains exactly:
`run_id`, independently inspectable `url`, `started_at`, `completed_at`,
`generator_revision`, `files` (the four output digests), `witness`,
`start_receipt_sha256`, `challenge`, `command`, `inputs`, `cwd`, `output`,
`output_was_absent`, `cache_disabled`, `exclusions_checked`, `exit_status`,
`case_count`, `primary_categories`, `witness_record_sha256`.
The last digest binds the retained witness record; local JSON assertions cannot
authenticate the witness. The three checks must be true, exit status 0, and roster
24 with three per category. External start/packet receipts bound the observed run;
local start/end timestamps are not server times. Copy the four exact generated
files to the private bundle root for replay and retain the original output dir.

## Receipts and isolated dispatch

All receipts use the controller projection:
`{comment:{id,html_url,issue_url,body,created_at,updated_at},sha256}`.
The digest covers canonical UTF-8 compact sorted-key comment JSON. Comments must
be unedited, retrieved independently from #299, and have the exact canonical body:
`{"study":"recalibrate-citation-grading","phase":"PHASE","commitments":{"FILE":"SHA256"}}`.
Only commitments are public; keep plaintext inputs, keys and transcripts private.

`receipts.json` maps phases to those receipts:

| Phase | Files committed |
| --- | --- |
| protocol | `protocol.json` |
| generation-start | `generation-start.json`, `challenge-history.json` |
| packet | `packet.json`, `answer-key.json`, `first.txt`, `second.txt`, `generation.json`, `generation-witness.txt` |
| dispatch-start | `dispatch-start.json` |
| first/second-dispatch | `READER-dispatch.json` |
| first/second-seal | `READER-dispatch.json`, `READER-output.json` |
| first/second-failure (optional) | `READER-failed-dispatch.json`, `READER-failed-output.json`, `READER-failure.json` |
| comparison | `comparison.json` |

There are nine receipts without failures, eleven with one failure per reader.
Unknown phases, extra attempts and tied timestamps at ordering boundaries fail.
Keep superseded receipts in the controller's historical record, not mixed into a
successful run's phase map.

Before either launch, `dispatch-start.json` pins exactly:
`packet_receipt_sha256`, `inputs` (first/second prompt digests), `reader` (the
protocol reader object), `replacement_limit:1`, `invocations` (first/second exact
command arrays), `observers` (first/second `{identity,session}` objects).
Observers must be independent of the operator and reader sessions. The generation
witness cannot serve as a reader. Identifiable strings require separate authentication.

Each `READER-dispatch.json` has exactly:
`reader`, `attempt` (1 or 2), `session`, `sent_at`, `completed_at`, `request`,
`input_sha256`, `output_sha256`, `platform_evidence`, `observation`.
`platform_evidence` is `{url,sha256}`; the digest must match retained independent
observer bytes at `READER-witness.txt` (or `READER-failed-witness.txt`). Its URL and
session must be independently authenticated by the verifier. That record must
show the observer's own invocation, actual launch, termination and completion or
output absence. It cannot be an operator's planned input or a reader self-report.
`observation` has exactly `observer`, `session`, `command`, `dispatch_start_sha256`,
`request_sha256` (canonical retained request), `output_sha256`, `launched_at`,
`completed_at`, all bound to the corresponding actual attempt.

For the generic recorder, `request` must be exactly
`{model,client,messages:[{role:"user",content:EXACT_INPUT}],tools:[],history:[]}`.
A recorder must independently establish this representation came from the actual
transport, including all wrapper context. An invented normalized JSON is not
proof. If this evidence is unavailable, stop.

For the native decoder, retain `READER-wire/trace.jsonl` and every referenced
`payloads/*.json` file (use `READER-failed-wire/` for a failed attempt).
The preregistered dispatch record's `wire` field binds the trace and the exact
inference request and response bytes. The frozen decoder verifies one
thread/turn/inference, matching call/completion IDs, no advertised tools, no
prior response, the exact wrapper and prompt, and the exact final provider
output. A trace without completion requires a separately sealed observation of
termination and output absence.

Review found two gaps in that frozen decoder. It accepted the outer
`protocol_event_observed` wrapper without checking the inner lifecycle type,
and it did not read the ancillary payloads referenced by that wrapper or the
session metadata. The retained sessions had only approved lifecycle events and
all references were present. The strict replay checks both event layers,
rejects tool and unknown events, reads every referenced regular file and
validates each complete byte inventory against the **post-comparison** witness
audit. The audit authenticates what is retained now and compares the observer's
original captures with the pre-review archive. The original seals bind the core
inference evidence and remain byte-identical. Local trace timestamps and opaque
response IDs still require the independent witness.

Output bytes are ordered JSON arrays of exactly `{id,verdict,rationale}`.
A failed first attempt is retained and externally sealed before replacement.
`READER-failure.json` contains `{reason,output_present}`. Retain empty output bytes
for witnessed absence and preserve exact malformed/partial bytes otherwise.
A complete valid verdict cannot be replaced. One replacement uses the same pinned
command/model/client and byte-identical input in a new session strictly after the
failure seal; a second failure stops. Never overwrite the first attempt.

Both successful outputs must be externally sealed before comparing verdicts or
running the frozen scorer. `comparison.json` contains exactly `not_before` and
`seals` (first/second seal projection digests), committed after both seals.
Raw transport parsing checks byte bindings; successful verdict parsing/scoring
waits for the complete seal/comparison gate.

## Replay and limits

```sh
python3 -I -B benchmarks/citation-recalibration/replay.py "$BUNDLE"
python3 -B -m unittest discover -s tests -p test_citation_recalibration.py
```

Replay exits 1 on missing/altered/inconsistent evidence. The strict entry point checks the separate `wire-audit.json` and
`wire-audit-receipt.json` before scoring. The nine prospective receipts stay in
`receipts.json`. The tenth is a post-comparison custody receipt. Even a consistent
bundle exits **2** and emits a consistency-only report, never a certification. Independent
review must authenticate witness identities, actual events, inventory completeness,
source adequacy and absence of an earlier unrecorded comparison. There is no
success override. Tests inject synthetic external records, not real timestamps.

The report preserves both readers, disputes, raw historical-anchor grades,
per-citation controls with denominators, overall/per-type agreement and error
fractions, abstentions, and sealed failed attempts. Disputes and abstentions stay
outside agreed grounded/ungrounded error denominators. Empty denominators remain
zero. The designed 24-case sample cannot estimate a production error rate or
justify grader adoption. The controller must publish a verified study outcome
linked to #299 before using it as evidence for #225.
