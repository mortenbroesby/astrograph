# Connecting-source qualification protocol

This is the approved `frontend-trace-connecting-source` qualification. It
tests whether ordinary Codex can produce a complete trace on both versions
of two independently labeled controls. The qualification stopped.

The preserved [initial failure](initial-failure.json) separates the prior
developer failure from the new harness's initial missing-module failure. In the
prior trial, three answers omitted the completion declaration citation even
though its source reached the model. The new negative replay keeps correct
prose and endpoints while removing the independently required connecting
support. It also substitutes the preserved obsolete implementation. Both
counterexamples fail for each new interaction.

The independent source preparer selected two contributor-owned Frontend Lab
interactions: an SVG child callback forwarded to parent selection state and an
imported child subtree reset through a changing React key. The
[frozen study](freeze.json) retains the preparer's questions, checkout
identities, citation alternatives, provenance anchors and negative
controls. It also pins executable inputs, benchmark code and both unscored
first-request receipts. Original source and raw transcripts stay private.

The prototype adds only the generic `GUIDANCE` constant in [proxy.py](proxy.py)
to `initialize.result.instructions`. It names no corpus, path, tool or symbol.
The existing launcher, tool schemas, retrieval engine and controller are reused
unchanged. The paired preflight must show this exact text in the first provider
request's developer discovery metadata for the candidate and nowhere in the
shell first request. The collector repeats that check for every scored session.
It does not accept a later appearance or a user echo as proof.

The eight-slot roster contains shell and candidate for both interactions and
both source versions, reversing their order after each edit. Questions and
client/model/effort/isolation/budgets match within every pair. Each slot has a
fresh export, empty cache and ephemeral profile. Each may launch only once;
existing terminal receipts are retained and an unfinished launch requires
controller reconciliation. Preparation never calls a provider.

The collector authenticates provider payloads with the existing audit, joins
model-visible output to actual Astrograph call IDs, and verifies path, bytes,
coordinates and exact current source. It retains failures and unknown formats.
The independent blind grade maps supporting claims to frozen facts. The final
message must match the retained answer bytes and completed terminal event;
grades bind answer, source version, manifest and criteria digests. Correct
coordinates alone never qualify. At least one complete independently labeled
connecting span must be both naturally supplied by Astrograph and cited in its
supporting claim. Whole-answer citation coverage remains a separate requirement.
Shell overlap records joint delivery and leaves unique contribution unknown;
it does not disqualify natural Astrograph use. All four candidate answers must
pass. Shell correctness is reported, not required. No quality or cost comparison
is authorized by a qualified result.

## Checks and observed results

Run these commands from the assigned worktree. `B` below abbreviates
`benchmarks/frontend-lab/trace-connecting-source`; the full paths are also usable.

```sh
B=benchmarks/frontend-lab/trace-connecting-source
python3 -B -m unittest discover -s "$B" -p test_trial.py -v
python3 -B "$B/replay.py" target/replay-review/astrograph target/replay-review/held-out-labels.json
node "$B/rules.mjs" target/replay-review/held-out-labels.json
python3 -X utf8 rust/tests/worktrees.py target/replay-review/astrograph -v -k test_byte_offsets_select_the_exact_excerpt
git diff --check
```

The benchmark suite passes 28 focused tests. [Public stdio observations](retrieval-observations.json)
cover released and prototype retrieval on all four source versions: eight
successful resolutions with exact current bytes/coordinates and identical
schemas and retrieval results. All four labeled negative controls are rejected.
[Actual graph-rule execution](rule-observations.json) uses original generated
links: both active rules retain the selected node and one direct consumer;
the indirect count changes from two to zero after retargeting. The preserved
inactive implementation still returns the transitive result. This exercises the
actual TypeScript rule, not React pointer delivery or browser rendering.

The source-bytes check in the verification commands passed against the pinned
installed release. The browser checks below exercise the actual controls.
The graph-rule replay above isolates the rule on a smaller generated graph.

## Controller continuation

First dispatch the two unscored plans with `launch.py dispatch PRIVATE_PREFLIGHT`,
then run `guidance.py PRIVATE_PREFLIGHT`. These probes have empty source exports,
one generic request per arm and no tool calls. Retain any failed attempt; do not
turn a later request into a first-request success. If the installed client
does not deliver the exact generic text, stop and retain that finding.

After paired visibility passes:

```sh
python3 -B "$B/trial.py" freeze --labels target/replay-review/held-out-labels.json --binary target/replay-review/astrograph --catalog target/replay-review/models.json --preflight PRIVATE_PREFLIGHT
python3 -B "$B/launch.py" prepare PRIVATE_STUDY --labels target/replay-review/held-out-labels.json --binary target/replay-review/astrograph --catalog target/replay-review/models.json
python3 -B "$B/launch.py" verify PRIVATE_STUDY
```

`PRIVATE_STUDY` must be a fresh direct child of `/private/tmp`. Independently
accept and publish the exact freeze before dispatch; the dispatch guard checks
committed freeze/artifact bytes and a private `freeze-acceptance.json` with
`independent_review: true`, `accepted: true`, exact `revision`, `freeze_sha256`
and the retained `preflight` directory. This is the existing controller-owned
freeze checkpoint, not a worker permission request. The controller creates that
receipt after review. Dispatch with `launch.py dispatch PRIVATE_STUDY` and retain
all eight terminal, event, provider-payload and source receipts.

`collect.py PRIVATE_STUDY` reconstructs delivery without assigning semantic
passes. `grade.py packets PRIVATE_STUDY` produces shuffled private answer packets
and a separate arm key. Give the semantic reviewer only the packets and frozen
source criteria. `blind/grades.json` must contain one entry per packet with its
`id`, `interaction`, `variant`, `answer_sha256`, `source_manifest_sha256`,
`criteria_sha256`, `blind: true`, `independent_review: true`, booleans for
`complete`, `factual_correctness`, `active_source`, `citation_support`, and
`supporting_claim_indices` mapping fact IDs to zero-based claim indices.
Use false judgments for a missing final answer; it remains a retained failure.
An independent transport reviewer should also check reconstructed calls, source
delivery and overlap. Run `grade.py finalize PRIVATE_STUDY` only after that
review. Keep its raw output private and publish a source-free result summary;
answers and raw source must not enter this directory.

## Independent trial preflight

The source labeler verified both original and retargeted controls in an
actual React browser session. Dependency Map kept eight direct consumers
while indirect consumers changed from twelve to zero. Render Detective's
parent counter reset to zero in the original and ten after retargeting.
Tile likes reset to zero in both versions. The old implementation remains
available as a stale-target control in both edited checkouts.

The unscored shell and prototype preflight each made one provider request
with no tool calls. Exact generic guidance appeared in the prototype's
first request and was absent from shell. Release stdio replay also resolved
both active imports on each version and authenticated the exact endpoint
bytes.

The frozen provenance anchors identify small spans that prove parts of a
connection, such as the active import line. A complete answer must still
cite the entire material chain. Attribution can count an anchor only when
an actual tool output delivered those bytes and an independently supporting
claim cites the range. A retained shell timeout can provide a valid
baseline receipt when its matched launch, tool inventory and first request
were authenticated.

## Scored outcome

All eight frozen attempts completed. The independent transport audit
verified 36 provider requests, eight distinct threads, exact final answer
bytes, and four matched question and source pairs. The exact guidance
appeared in all prototype first requests and was absent from shell. Every
session received material source for all nine frozen facts.

| Interaction | Version | Shell fully grounded | Prototype fully grounded |
| --- | --- | --- | --- |
| Dependency Map | Original | No | No |
| Dependency Map | Retargeted | No | No |
| Render Detective | Original | No | No |
| Render Detective | Retargeted | No | No |

All eight answers gave the correct visible outcome and cited the active
implementation. Each omitted at least one frozen source connection or
required citation range. Both retargeted Dependency Map answers also called
the old implementation recursive. It iterates over an expanding map.

All four prototypes had the discovery tool available in the first
request. None invoked discovery, and the Astrograph function namespace
never surfaced in any scored request. All tool calls used shell, usually
starting with a text search for the visible control. There is no
Astrograph-delivered citation or shared delivery to attribute. This locates
the adoption gap before a direct Astrograph tool choice.

The [eight retained grades and receipts](results.json) record a
**stopped** qualification. The original OpenSpec journey still needs a
complete cited trace after retargeting and reliable ordinary Astrograph
use. This trial establishes neither comparative quality nor cost benefit.
