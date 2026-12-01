# Frontend trace evidence handoff

This qualification asks whether Codex can explain a complete frontend
interaction with source citations before and after the implementation is
retargeted. The local prototype changes one field in the MCP initialization
response. The approved contract and rubric are recorded in [freeze.json](freeze.json).

## First failure and single treatment

[initial-failure.json](initial-failure.json) and [discovery.json](discovery.json)
retain the actual unscored discovery replay supplied with this workspace.
The auditor checks the current wrapper, client, release and catalogue against
the probe pins and records provider-payload digests. It examines provider
requests and discovery output, not the model's retrospective list of tools.

At discovery limit 2, `+astrograph search code` offered `search_code` and
`read_selected`, omitting `follow_import`. Explicit binding intent
`+astrograph follow import local binding` offered `follow_import` and
`read_selected`. Neither probe called an underlying tool or shell. This
reproduces the discovery boundary, without establishing that its correction
would fix the predecessor's uncited-import answers.

The only candidate surface is `initialize.result.instructions` in
[proxy.py](proxy.py). Its exact generic text is frozen in [freeze.json](freeze.json).
The visibility receipt shows that the unchanged client places this text in
the **tool-search source description inside developer-role additional tools**.
It is not a standalone developer message. The released arm uses the identical
proxy and forwards the original initialize response. Tool schemas, retrieval,
source evidence and response budgets are unchanged. The real server and
`bin/astrograph-codex` are untouched. No repository-specific treatment text is used.

The unscored probe verified that the guidance reaches Codex. Qualification
still requires the candidate to use active binding evidence in a complete
answer on both source versions.

## Held-out source and frozen plan

An independent source reviewer selected Merge Bouncer extra-time and labeled
both source versions before this implementation. The review digest and complete
source inventories are frozen. The staged review is
`target/replay-review/held-out-source.md`; this is source-label evidence, not
independent approval of this freeze. The exact question asks about the extra-time
button's first and repeated use, with no tool, file or symbol hints.

The source is the existing local Frontend Lab corpus at
`1f7ac856af8054cdc1fedd9a9d54637fb2415771`, tree
`48cf57078af22a87803f92059ccc4e4478211380`. The independent original and edited
566/567-file manifests match. The local retarget copies `rules.ts` to
`deadline-rules.ts`, changes the extension and feedback from 10 to 7, and changes
the import specifier. The inactive original module and old +10 UI label remain
distractors. The prior [corpus instructions](../README.md) identify its origin.
Only source identities, independently written labels and diagnostic summaries
are included here; upstream source, excerpts, assets and raw private transcripts
are not redistributed. Local exports are controller-provided evaluation inputs.

The freeze pins Codex CLI 0.162.1, the exact executable, released Astrograph 2.1.0,
model catalogue, `gpt-6.1-sol`, low reasoning, context window 500000, dependencies,
command templates and all six slots. Every arm receives the same question and
JSON citation-format request. There is no eight-line citation cap; format is
reported separately from source support. Each slot has a new ephemeral client
profile, complete export, empty cache and a 100-second deadline. There is one
launch per slot. Token and money limits are unset and explicitly recorded.

| Slot | Source | Available tools |
| --- | --- | --- |
| 1 | Original | Shell |
| 2 | Original | Released Astrograph and shell |
| 3 | Original | Candidate Astrograph and shell |
| 4 | Retargeted | Candidate Astrograph and shell |
| 5 | Retargeted | Released Astrograph and shell |
| 6 | Retargeted | Shell |

This is a qualification roster, not a repeated effectiveness comparison. The
same shell sandbox denies the oracle, this repository, siblings, earlier staged
exports and shell network while permitting the slot's own source. Effective
permissions must still be audited from each live client's receipt.

Required facts cover the running control, stable hook state, returned handler,
component forwarding, handler guard/call/refresh, imported name and module
specifier, playing guard, once-only state change, continuing clock and HUD.
The freeze contains exact blobs, display intervals and half-open byte ranges.
Optional details must also be supported when asserted. Independent semantic
review must bind each fact to its supporting final claims, with answer digests.
The helper `trial.evidence` checks those claims' citation coverage only and
never establishes factual correctness or tool provenance.

`trial.outcome` requires six independent audits. Both shell and candidate must
be complete on both versions, and both candidates must naturally use Astrograph
evidence for the active binding. Released failures remain in the report but do
not by themselves fail the qualification. A failed gate returns `stopped`, with
failed checks; a missing roster or review remains pending. Savings are always
false. The automatic collector never emits qualification.

## Checks and observations

The deterministic replays verify both current rules and the inactive sibling.
After one second elapsed, the original moves remaining/deadline from 44/45 to
54/55 and the retarget to 51/52. Both ignore repeat and ended-round attempts.
Later ticks use the updated deadline. The source labels trace the React
wiring. The pure rule replay executes the TypeScript modules.

Run from the Astrograph root with the prepared release, fixture, model
catalogue and shell Node 22:

```sh
python3 -B -m unittest discover -s benchmarks/frontend-lab/trace-evidence-handoff -p test_trial.py -v
python3 -B benchmarks/frontend-lab/trace-evidence-handoff/trial.py verify --fixture target/replay-review/held-out-fixture --binary target/replay-review/astrograph --catalog target/replay-review/models.json
node benchmarks/frontend-lab/trace-evidence-handoff/rules.mjs target/replay-review/held-out-fixture
python3 -B benchmarks/frontend-lab/trace-evidence-handoff/replay.py target/replay-review/astrograph target/replay-review/held-out-fixture
python3 -B benchmarks/selected_stdio.py target/replay-review/astrograph
```

[rule-observations.json](rule-observations.json) and
[retrieval-observations.json](retrieval-observations.json) record the exact
outcomes. Both released and prototype proxy returned the same four expected
current binding results and passed selected-source freshness in scan and
persistent modes. The guided replay supplies the import sites. Qualification
depends on the ordinary Codex sessions, their citations and blind review.

## Scored replay

Prepare a fresh private receipt directory. Verify the plans and source scope,
obtain independent review and publish the exact freeze commit before dispatch.
Dispatch checks the committed inputs and retains one attempt per slot.

```sh
python3 -B benchmarks/frontend-lab/trace-evidence-handoff/launch.py prepare PRIVATE_ROOT target/replay-review/held-out-fixture target/replay-review/astrograph target/replay-review/models.json
python3 -B benchmarks/frontend-lab/trace-evidence-handoff/launch.py verify PRIVATE_ROOT target/replay-review/held-out-fixture target/replay-review/astrograph target/replay-review/models.json
python3 -B benchmarks/frontend-lab/trace-evidence-handoff/launch.py dispatch PRIVATE_ROOT target/replay-review/held-out-fixture target/replay-review/astrograph target/replay-review/models.json
python3 -B benchmarks/frontend-lab/trace-evidence-handoff/collect.py PRIVATE_ROOT
```

Keep raw receipts private. Bind blind judgments to exact answer digests before
decoding the treatment and inspect each session's tool offer, call, source
delivery and citations. [results.json](results.json) records the current
trial status. The collector retains terminal failures without granting
evidence for unavailable transport.

## Observed outcome

The [independently reviewed freeze](https://github.com/mortenbroesby/astrograph/commit/4d516cf28cddbe24fc7c000d81b09aa41c891b02)
was published before dispatch. All six sessions completed and passed launch,
tool, source and shell-scope audit. Independent transport review matched every
answer and event digest, the fixed user prompt and model settings, and the
candidate-only initialization guidance in actual provider requests.

| Treatment | Used Astrograph | Cited the active import | Complete trace |
| --- | ---: | ---: | ---: |
| Shell | 0/2 | 1/2 | 0/2 |
| Released Astrograph available | 0/2 | 1/2 | 0/2 |
| Prototype available | 2/2 | 2/2 | 0/2 |

Both prototype sessions used tool discovery first, called `search_code` twice
and `follow_import` once, and also used shell. Each import result matched the
current source at both ends. Blind review confirmed both answers cited the
import and the corresponding rule. All six answers identified the right clock
change and avoided attributing retargeted behavior to the inactive sibling.

Shell delivered both import anchors before `follow_import` in each
prototype session. Shell also delivered every cited active rule span before
the answers. The report records both tool calls and citation matches. It marks
attribution to Astrograph as unknown because both channels supplied the cited
evidence.

The qualification outcome is **stopped**. No answer explained the hook's round
ownership, the handler returned by the hook, and the corresponding component
wiring. All six gave click and clock-display details without citing the
running-only control gate or the HUD's connection to the updated round.
Both prototype sessions had already received exact lines for hook ownership
and the returned handler. The original prototype session received exact lines
for every required fact across Astrograph and shell. The gap persisted from
available evidence to the final explanation.

The [results](results.json) retain each slot, digest, semantic grades and
source support. Both prototype rows also record the unresolved attribution
gate. No comparative effectiveness or cost measurement ran.
