# Trace Bass step 2 and flight restart

Can a developer follow two visible controls through the active state update and its observable effect, even when the previous implementation remains in the checkout? The qualification compares the same plain question with ordinary shell tools and with Astrograph also available. Four matched pairs cover two controls on their original and retargeted source.

## Prepare the prospective freeze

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
checks the staged source, wrapper and client, and requires unused reservations.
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

After all eight terminal receipts exist, run `score_qualification.py packets PRIVATE` once. Export the shuffled verbatim packets, matching immutable sources, rubric and material facts to an isolated reviewer. Render its input with `grader_input.py EXPORT`. Keep the arm key, tool history and original questions outside that export. Bind the independent grades to the original answer bytes, then run `score_qualification.py score PRIVATE --decoder DECODER` with the pinned decoder environment. The full stock tool offers are recorded in [tool-offers.json](tool-offers.json). The available arm includes the stock MCP resource helpers. Report any selections separately from calls to Astrograph.

The live qualification stopped. The [measured result](results.md) links all eight judgments and the separate query replay. For read-only reproduction use the retained paths in the owning worktree’s ignored `target/replay-review/inputs.json`, with the private roster and pinned decoder interpreter. The [receipts](receipts.json) identify the exact inputs, grades and private capture archive by digest. Running the score command against those captures reproduces [observations.json](observations.json).
