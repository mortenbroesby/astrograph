# Does asking for exact supporting lines improve the answer?

This diagnostic compares two ordinary questions about each control in both source versions. The eight sessions use the same source, model, tools and budget as the direct-visibility qualification. Each pair changes only the wording about citations. The scoring rubric requires current evidence for every material step in the explanation.

The supervisor owns the scored roster. A worker preparing the benchmark must stop before any provider dispatch until an independent reviewer accepts the committed freeze, full private roster digest and exact proposed launch. Preserve each attempt and reservation once. Blind grading uses the verbatim answers, the original material facts and isolated source copies. Record any wording or tool disclosure in an answer. Resolve absolute references relative to the matching exported corpus. Keep all original bytes for the machine audit.

The reported wording result requires four fully grounded revised answers, a strict gain over the original question, and verified request and answer evidence. Record natural use, source spans and shell overlap separately. A fresh qualification and matched effectiveness comparison remain open.

Preparation and check results are in [results.md](results.md). The public
[freeze](freeze.json) binds the diagnostic helpers, unchanged predecessor inputs
and private eight-slot roster digest. It contains no slot-to-condition key.
It is a preparation record, not independent acceptance or a scored result.

Run the standalone offline checks from the repository root:

```sh
python3 -B -m unittest discover -s benchmarks/frontend-lab/trace-exact-lines-diagnostic -p test_diagnostic.py -v
python3 -B benchmarks/frontend-lab/trace-exact-lines-diagnostic/single_line_controls.py PRIVATE_STAGES
python3 -B benchmarks/frontend-lab/trace-exact-lines-diagnostic/check_wording_freeze.py PRIVATE_STAGES BINARY CATALOG
```

`freeze_wording_roster.py DESTINATION FIXTURE_ROOT BINARY CATALOG` prepares a new
roster only when one does not already exist. Preserve the existing roster on
resume. `verify_matched_questions.py PRIVATE_STAGES BINARY --opaque` reconstructs
every plan and checks source identity without launching a session.

After the controller's review and dispatch, use `score_wording.plans_from_roster`
and the unchanged `assess.packet_rows` / `assess.packets` to create the private
blind packets. `grader_packet.export` copies verbatim answers, the unchanged
rubric and verified source copies into the review directory, removing the
question text from the source labels. The controller must isolate that directory
from the private roster, traces and this worktree for independent grading. Record
any condition disclosure in final prose or citation paths. Return grades in the
predecessor schema to `PRIVATE_STAGES/blind/grades.json`.

`score_wording.score` takes the accepted private roster digest, pinned settings,
original labels and the authenticated delivery decoder. Its `attempts` retain
the four blind quality judgments, exact citation audit, current Astrograph
delivery spans, cited supplier spans and shell overlap. Its `wording` summary
reports natural use separately and requires authenticated requests for a citation
signal. Tool use is not required for the wording signal; the later qualification
has its own natural-use criterion. Keep every failure and unknown observation.

## Reproduce the result

Run the offline replay using the retained private stages at their original paths, the pinned executable and model catalog, and the clean decoder checkout. Use the decoder's Python environment. The replay verifies the frozen score and records each terminal tool response that reappeared in a provider request.

```sh
study=benchmarks/frontend-lab/trace-exact-lines-diagnostic
"$decoder_python" -I -B "$study/wording_replay.py" "$stages" "$binary" "$catalog" "$decoder" > "$private_report"
python3 -B - "$private_report" "$study" <<'PY_CHECK'
import hashlib, json, pathlib, sys
report_path, study = map(pathlib.Path, sys.argv[1:])
raw = report_path.read_bytes()
report = json.loads(raw)
corrections = json.loads((study / "review-corrections.json").read_bytes())
for key in ("authenticated_wording", "citation_control_reconciliation"):
    assert report.pop(key) == corrections[key], key
assert report == json.loads((study / "observations.json").read_bytes())
assert hashlib.sha256(raw).hexdigest() == corrections["full_replay_sha256"]
print("Historical observations and corrections verified")
PY_CHECK
```

[Measured results](results.md) · [Blind review and capture receipts](receipts.json)

To reproduce the grader input digest, run `python3 -B blind_material.py PRIVATE_EXPORTED_PACKET_DIR` from this directory. The private export contains verbatim answers, their byte offsets, the original material facts and matching source files. The generated input omits the question, tool history and slot map. Local capture paths and the decoder interpreter for a read-only replay can be recorded in the ignored `target/replay-review/inputs.json`.

The replay authenticates the unchanged inherited helper and all transitive scoring
inputs through [replay-inputs.json](replay-inputs.json), whose SHA-256 is pinned in
the entry point. It checks source bytes before executing the helper and rejects
symlinks, shadows and altered bytecode. Intermediate diagnostic or predecessor
Git commits are unnecessary; an integrated squash checkout or source export can
replay the evidence. The separate decoder still requires its pinned clean checkout.

[Review corrections](review-corrections.json) reconcile the historical public
citation controls with the distinct controls in the frozen artifact, retaining
both sets of answer digests and missing facts. `wording` remains the historical
summary. `authenticated_wording` independently reports the question/answer and
citation gate, without treating late source-delivery decoding as a question or
answer authentication failure. Supplier spans and delivery failures remain in
the per-attempt rows. Run `python3 -B -m unittest discover -s benchmarks/frontend-lab/trace-exact-lines-diagnostic -p 'test_*.py'` to exercise the scoring, tool outcome and helper-loading controls.
