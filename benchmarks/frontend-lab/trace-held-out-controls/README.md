# Trace Bass step 2 and flight restart

Can a developer follow two visible controls through the active state update and its observable effect, even when the previous implementation remains in the checkout? The qualification compares the same plain question with ordinary shell tools and with Astrograph also available. Four matched pairs cover two controls on their original and retargeted source.

## Supported offline review after the trial

The qualification remains **stopped**. No command in this section starts a
provider session. Locate `PRIVATE`, `SOURCE`, `BINARY`, `CATALOG`, `DECODER` and
`DECODER_PYTHON` from `target/replay-review/inputs.json` (`private_stages`,
`reconstructed_fixture_root`, and `pinned_inputs`). Run from the repository root:

```sh
"$DECODER_PYTHON" -B benchmarks/frontend-lab/trace-held-out-controls/replay_review.py --historical
"$DECODER_PYTHON" -B benchmarks/frontend-lab/trace-held-out-controls/replay_review.py
"$DECODER_PYTHON" -B benchmarks/frontend-lab/trace-held-out-controls/score_qualification.py score "$PRIVATE" --decoder "$DECODER"
"$DECODER_PYTHON" -B benchmarks/frontend-lab/trace-held-out-controls/exercise_mixed.py
"$DECODER_PYTHON" -B benchmarks/frontend-lab/trace-held-out-controls/exercise_capture.py
python3 -B benchmarks/frontend-lab/trace-held-out-controls/replay_restart.py
python3 -B -m unittest discover -s benchmarks/frontend-lab/trace-held-out-controls -p 'test_*.py' -v
```

`replay_review.py --historical` authenticates the unchanged freeze, dependencies
and original helper bytes retained in `historical/`, then requires exact parsed
JSON equality with `observations.json`. It reads current files directly and needs
no unmerged Astrograph ancestor. The default command and normal score entry point
use the corrected transport: first-request verification is separate from later
protocol eligibility; call errors cannot erase earlier authenticated spans, tool
selections, usage or shell-delivered line evidence. An invalid continuation
blocks source credit from that request onward and prevents qualification.
Unobserved, invalid or undecodable calls supply no spans. A verified failed call
is retained without invalidating earlier valid delivery. Exact captures remain
untouched. These corrections establish no new client result.

`exercise_mixed.py` appends synthetic later events to **disposable capture
copies** of recorded slot 8, including payload files and checked reference
digests. Its six existing failed, unobserved, invalid-receipt, undecodable,
broken-continuation and wrong-source controls retain the original assertions.
It uses the actual audit payload reader, delivery parser and source authenticator,
with no mocks of audit, request loading or aggregate results.

`exercise_capture.py` changes real late request/invocation bytes in a disposable
copy. It exercises model, effort, offer, namespace, shell scope, bad digest,
malformed payload, malformed trace bytes and malformed event structure. Each
case runs the public `score_qualification.py packets` and `score` commands with
`--capture-copy COPY`, preserving the original frozen roster, plans, source and
bound grades. Copy routing changes only receipt/source I/O; scope and first
request checks still use the original logical source identity. Clean copies
must exactly reproduce the authentic eight-session score. No packets or captures
in the scored roster are changed.

A protocol fault closes further source proof, while separately readable calls,
terminal receipts and usage remain observable. Malformed JSONL stops trace
scanning at that line. Historical raw payload references contain no content
hash; the native reader validates reference kind, ID and path. The correction
also checks a `sha256` when supplied on a replay reference. The semantic controls
supply refreshed reference digests; the integrity control leaves a stale digest.
These synthetic digests exercise integrity handling and do not retroactively
provide cryptographic provenance for historical raw payloads.

`replay_restart.py` verifies the measured binary SHA and both full source
manifests before starting local stdio, then checks all six original query
summaries and the full canonical output digests and authenticated span identities
in [restart-replay-pins.json](restart-replay-pins.json). This is a new deterministic
verification of the separate manual diagnostic, not a reconstruction of missing
historical raw outputs. The original manual record remains unchanged. Its path
lists were sorted summaries; the new pins retain actual hit order. Directory
globs return partial coverage, so their two/three hits do not establish exhaustive
coverage or a qualified answer.

For **future unused preparation only**, the normal `prepare_roster.py prepare`,
`prepare_roster.py verify` and `check_preparation.py` commands below now check
execute permissions on the copied wrapper and executable targets as well as
bytes, symlinks, plans and inventory. Use a fresh private roster and its newly
created receipt, never the scored roster or its historical receipt. The mutation
checker uses disposable target copies, restores every change, and verifies that
no launch, terminal or process reservation remains. These are preparation
checks; live dispatch and review belong to the controller. The controller must
run the normal roster verifier immediately before any future dispatch.

## Historical pre-dispatch preparation

The following describes the original freeze and preparation sequence. Its
pending-review and zero-dispatch fields describe that point in history; the
subsequent eight-session result is recorded in `receipts.json` and
`observations.json`. They are not current instructions to redispatch.


The controller has rehearsed both fixture exports, all 52 citation controls, the eight opaque launch plans, per-call delivery authentication, and blinded input construction. The private preparation manifest and the pinned client, adapter, catalog, fixture repository and decoder locations are discoverable from the owning worktree's ignored `target/replay-review/inputs.json`. These inputs contain rehearsal evidence only. Reuse the existing benchmark modules and keep the case-specific evidence in this directory.

Prepare and verify a fresh roster in a new private directory. Freeze the exact questions, source and control digests, scorer, rubric, tool offer and all launch settings. Record the private roster digest in the public evidence without revealing opaque stage names. Prior qualification runs provide reusable first-request, terminal, supplier and blind-grade checks. Preserve partial supplier evidence and any failed tool calls. The supervisor owns live dispatch and blind grading after independent review accepts the committed freeze, private roster digest and exact launcher. Until then the preparation has no scored outcomes.

## Local preparation and replay

Run from the repository root, using the local inputs named in ignored
`target/replay-review/inputs.json`. No command below starts a provider client.
The destination arguments must be new paths; keep the roster directly under
`/private/tmp` with mode 0700. This preserves opaque names and source isolation.

```sh
python3 -B benchmarks/frontend-lab/trace-held-out-controls/rebuild_fixtures.py REPOSITORY NEW_SOURCE_ROOT benchmarks/frontend-lab/trace-held-out-controls/source-labels.json
python3 -B benchmarks/frontend-lab/trace-held-out-controls/verify_citation_controls.py NEW_SOURCE_ROOT benchmarks/frontend-lab/trace-held-out-controls/source-labels.json
python3 -B benchmarks/frontend-lab/trace-held-out-controls/prepare_roster.py prepare NEW_PRIVATE_ROSTER NEW_SOURCE_ROOT BINARY CATALOG
python3 -B benchmarks/frontend-lab/trace-held-out-controls/prepare_roster.py verify NEW_PRIVATE_ROSTER NEW_SOURCE_ROOT BINARY CATALOG
python3 -B benchmarks/frontend-lab/trace-held-out-controls/check_preparation.py NEW_PRIVATE_ROSTER NEW_SOURCE_ROOT BINARY CATALOG
```

The control replay must equal `citation-controls.json` as parsed JSON, including
all question and answer digests. The roster checker reconstructs each command,
checks the staged source, wrapper and client, and accepts only the original plan, corpus, tools and cache entries in each unused stage.
`check_preparation.py` temporarily mutates private preparation files, verifies
rejection and restores each file, then verifies the restored preparation. Run
this before independent freeze review, never against a dispatched roster.

The private `roster.json` retains opaque names and plan digests. Its digest and
the prospective settings are in [prospective-freeze.json](prospective-freeze.json).
Pass `--receipt benchmarks/frontend-lab/trace-held-out-controls/prospective-freeze.json`
to `prepare_roster.py verify` to check the published receipt as well. The receipt
pins the source labels, control answers, rubric, preparation code, predecessor
helpers, contract and linked specs. It records an equal 100-second session
deadline, 500,000-token context, and no hard token or money limit. These are
prospective settings; actual first requests and inventories remain unobserved.

[Browser witness](browser-witness.json) carries forward the controller's
observations after checking their hashes against its pinned preparation
manifest. Raw source and private captures remain outside this directory. The
fixture export comes from the existing local Frontend Lab corpus at commit
`1f7ac856af8054cdc1fedd9a9d54637fb2415771`; the builder retains the old modules
and changes only the active import and the registered behavior expression.
This preparation publishes identities and summaries, not fixture source.

The controller must commit and independently review the prospective freeze,
private roster digest and exact launcher before dispatch. It then owns all
eight launches, first-request and per-call delivery authentication, blinded
exact-answer grading and the final `stopped` or `qualified` decision. Retain
successful delivery when a later call fails, all shell outcomes and fallbacks,
and shared suppliers. Shared evidence has unknown unique attribution. A
preparation pass establishes neither natural adoption nor qualification or
comparative effectiveness. See [results.md](results.md) for this attempt's checks
and remaining work.

## Score the live sessions

After all eight terminal receipts exist, run `score_qualification.py packets PRIVATE` once. Export the shuffled verbatim packets, matching immutable sources, rubric and material facts to an isolated reviewer. Render its input with `grader_input.py EXPORT`. Keep the arm key, tool history and original questions outside that export. Bind the independent grades to the original answer bytes, then run `score_qualification.py score PRIVATE --decoder DECODER --prepublication` with the pinned decoder environment for the first score, before publishing receipts. Subsequent scoring verifies the archived observations and published blind grade and packet digests. The full stock tool offers are recorded in [tool-offers.json](tool-offers.json). The available arm includes the stock MCP resource helpers. Report any selections separately from calls to Astrograph.

The live qualification stopped. The [measured result](results.md) links all eight judgments and the separate query replay. For read-only reproduction use the retained paths in the owning worktree’s ignored `target/replay-review/inputs.json`, with the private roster and pinned decoder interpreter. The [receipts](receipts.json) identify the exact inputs, grades and private capture archive by digest. Use the supported historical command above for exact reproduction of [observations.json](observations.json); the corrected score adds explicit protocol and shell evidence fields.
