# Full frontend trace qualification

This qualification checks whether ordinary shell and directed Astrograph can
each explain the complete projector path on both source versions. A fresh
session must trace the click to the round state, cite the active rule and
explain the reveal and miss. The qualification stopped after the four live
sessions and independent review. Frozen base `37bcbc883324bfa6da821f2d76e189452ae488bb`.

[freeze.json](freeze.json) pins the question, source identities, required
facts, alternative source spans, exact coordinates, four scheduled sessions
and client settings. A blind reviewer may bind one or more cited claims to
a fact. Those claims must together cover the material expressions.
The guard, reveal, miss feedback and state changes remain required. Exact
wording of the hint, component styling and the audio call are optional details. A citation
from an unrelated claim cannot fill a missing edge without reviewer support.

The labels refine the existing independent
[projector source labels](../../../../openspec/changes/trace-frontend-behavior/projector-trace-labels.md)
and the supplied independent review in `target/replay-review/local-inputs.md`
(digest in the freeze). That review inspected both exports and executed their
TypeScript rules. A separate reviewer checked the complete freeze and
wrong-target controls before inference. Source remains
in the existing local fixture; no upstream excerpts or private transcripts are
included here. Full-export manifests authenticate 566 original and 567 edited
files at Frontend Lab `1f7ac856af8054cdc1fedd9a9d54637fb2415771`.

The diagnostic replays exercise the following evidence.

- [initial-failure.json](initial-failure.json) records the first failing case.
  The historical scorer rejects a handler citation at 307–314 because its frozen
  range starts at 305. The new checker accepts the actual click expressions at
  307–311 and identifies the control at 314. That narrower answer still fails
  the full journey. Historical grades are preserved.
- [occurrence-observations.json](occurrence-observations.json) retains the historical first
  successful retrieval diagnostic: 20 calls and 80 authenticated live rows per
  checkout, with `perform-export` and `feedback-miss` missing under its older
  rubric. Its referenced freeze (`ce94f291…`) is absent, so its grades cannot be
  reproduced from the final freeze. Do not treat it as final-rubric evidence.
  [occurrence-final-observations.json](occurrence-final-observations.json) records
  the same inputs and 20-call policy replayed against the final rubric: 80 live
  rows per checkout, with only `perform-export` missing. `--occurrence-only`
  keeps the two import checks and 18 occurrence queries, omits selected reads,
  and emits only summary evidence and an operation digest. Some occurrence
  responses report omission even though they contain the relevant source lines.
- [observations.json](observations.json) records the diagnostic with targeted
  selection/read expansion: 24 calls and 82 authenticated rows per checkout,
  covering all 19 frozen evidence facts per variant. Both active imports resolve to `game.ts`
  originally and `projector-game.ts` after retargeting. The two added declarations
  are read as `current` in the same server. Every excerpt is checked against
  disk bytes and display coordinates before source is discarded from the report.
- `rules.mjs` executes the actual TypeScript rule modules. It observes reveal
  at (1, 2) original and (2, 2) edited. Opposite horizontal, wrong vertical,
  missing slide, unlit wick, wrong room and far miss preserve the same state
  object in both exports. Edited inactive `game.ts` fails at the edited target.

These are label-guided checks, with names and files supplied by the oracle.
They demonstrate a source-expansion remedy, not natural tool selection or a
complete model explanation. No retrieval ranking or Rust product code changed.
The source rule execution does not execute React hooks, click delivery, rendered
feedback or the browser. The callback forwarding, round commit and dialog close
remain grounded source inferences. Revealed state does not establish that the
separate portrait modal opens. Provider usage, elapsed client costs, natural
adoption, in-session retarget visibility and savings remain unknown.

Run from the Astrograph root with the existing local released binary and fixture:

```sh
python3 -B benchmarks/frontend-lab/trace-qualification/qualification.py verify --fixture target/replay-review/projector-fixture --binary target/replay-review/astrograph
python3 -B -m unittest discover -s benchmarks/frontend-lab/trace-qualification -p test_qualification.py -v
python3 -B benchmarks/frontend-lab/trace-qualification/replay.py target/replay-review/astrograph target/replay-review/projector-fixture
python3 -B benchmarks/frontend-lab/trace-qualification/replay.py target/replay-review/astrograph target/replay-review/projector-fixture --occurrence-only
node benchmarks/frontend-lab/trace-qualification/rules.mjs target/replay-review/projector-fixture
python3 -B benchmarks/selected_stdio.py target/replay-review/astrograph
python3 -B -m unittest discover -s benchmarks/native-cli-trial -p test_trial.py -v
git diff --check
```

Local checks passed for 20 focused controls, 11 preserved preflight tests,
both source exports, both rule modules, full diagnostic coverage in both trees,
and selected-source freshness in scan and persistent modes. The freshness
scenario is the **Stale selections** check selected from
[the Rust verification guide](../../../../docs/rust-verification.md). It exercised
the actual released Astrograph 2.1.0 binary, SHA-256
`45936b492ce596a2943ac2bce5c9c24505d93548d6d755d51c3d662668350281`.
The tests challenge same-length stale bytes, wrong checkout, symlinks, inactive
module with correct answer text, wrong sibling export in the correct module,
rendering geometry, missing forwarding edge, claim-level evidence laundering,
split citations, invalid coordinates and permitted alternatives. Synthetic
coverage controls always leave factual/edit/tool correctness unknown and never
emit qualified.

Friction: the first diagnostic requested occurrence limit 20; the real MCP
boundary rejected it with `-32602`, “limit must be an integer from 1 to 10”.
Correcting the caller to the advertised limit 10 allowed replay; no product or
acceptance was changed. The previous all-lines handler requirement is retained
as a failure control.

## Live qualification

Run [launch.py](launch.py) from the committed freeze. The adapter verifies the
full source inventories and generates exactly four isolated slots. Each slot
permits reads of its own source export and denies old staged exports under
`/private/var/tmp`. It reuses
the published [launcher](../../native-cli-trial/preflight.py) for executable
checks, process deadlines, private auth handling and one-shot receipts.
Use its `prepare` action first and inspect the resulting plans before
`dispatch`. Both actions take the private receipt directory, prepared
fixture parent, released executable and pinned model catalogue.

Use the published [audit](../../native-cli-trial/audit.py) to verify source
and tool scope, model settings and receipt identity. The treatment label
`directed` maps to the audit's `mcp` arm. Bind blind per-fact judgments to
answer digests and supporting claim indices. Qualification requires all four
sessions to pass source, factual, citation, edit and provenance checks. An
observed failure stops qualification. A matched ordinary-use cost comparison
requires a separate contract and a `qualified` outcome.

## Observed outcome

The [committed freeze](https://github.com/mortenbroesby/astrograph/commit/b5a25cf98ad8319d9fd5deaa1d623dede1aacd24)
was published and independently reviewed before dispatch. Effective sandbox
checks allowed each slot's own source and denied sibling and prior staged
exports. The offline MCP checks resolved the current active rule on both
versions. All four live sessions completed and passed the source, wrapper,
tool inventory and permission audits.

| Treatment | Completed | Correct current target | Qualified |
| --- | ---: | ---: | ---: |
| Ordinary shell | 2/2 | 2/2 | 0/2 |
| Directed Astrograph MCP | 2/2 | 2/2 | 0/2 |

The independently blinded review found all four answers exceeded the frozen
eight-line citation cap. Each cited the current rule file and gave the right
dial settings. None cited either active import. One answer stated and cited
the complete callback wiring. The others omitted at least one forwarding
edge. Three described a miss as leaving the reveal flag false, although the
rule returns the existing state and preserves an earlier reveal.

The [results](results.json) include per-fact blind grades and audit summaries.
A diagnostic split the original long ranges without changing which lines they
covered. Every answer remained incomplete under the blind review's supporting
claims. The original format and qualification verdicts are preserved.

Both directed runs used MCP searches and supplemented them with shell.
Each discovery request asked for two tools. The provider requests offered
`search_code` and `read_selected`, and neither offered `follow_import`.
The same release returned all three tools to the offline handshake. This
identifies a gap between server capability and the tools the model could call
in these runs. It does not show that offering one more tool would complete
the answer. The corrected source-delivery diagnostic authenticates the exact path,
line/span and live text together in one output row or block. Numbered shell
blocks are bound by call ID to the literal read pipeline; path-prefixed rg rows
and MCP JSON excerpt rows carry their own path and coordinates. Bare
number-colon rows require exactly one literal single-file `rg -n` in that
invocation. Other commands must be recognized numbered reads or the retained
multi-file brace search with at least two existing literal file alternatives.
Multiple single-file searches, unknown forms and exact-line mismatches fail
closed.
Identical text in an inactive sibling without active-path evidence cannot count.
The four audited receipts contain both callback links, the project action and
the active rule. The edited shell run received both callback lines in a
single-file `rg -n` response. Both active import lines reached three runs,
including both directed runs. None cited them. Recollection preserved all four
answers, scores and verdicts.

The controller outcome is **stopped**. No matched cost study ran. The next
product diagnostic should check whether the binding tool becomes discoverable
from the behavior investigation and whether the client uses the verified
connection in its answer. Freeze a citation policy that separately reports
range length and checks source support. A complete answer must still establish
the current binding and every required causal link. Held-out success and
natural tool selection remain open.

Replay the sanitized transport and delivery audit with
`python3 -B benchmarks/frontend-lab/trace-qualification/collect.py PRIVATE_ROOT`.
The receipt directory contains private client traces and the anonymous grading
packet. The repository records their digests and judgments.
