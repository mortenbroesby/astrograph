# Ordinary frontend trace completion

This qualification tests whether ordinary Codex can answer a plain question
about a fresh control and prove how it reaches the state change in current
source. The [answer-order diagnostic](../trace-answer-coverage/README.md#observed-contrast)
found that the previous answers still missed state ownership and forwarding
when Codex had the complete source. This trial asks for those connections
directly and tests one generic source-proof instruction in the prototype.

## Fresh interaction

The [freeze](freeze.json) pins Frontend Lab's **Room to think** demo, its full
source inventories and exact citation alternatives. The question asks what
happens when the developer clicks **Compare on main thread** with 500,000
selected. It asks which range actually counts and which component owns the
status state. Each session receives the same question and citation format.

The original main-thread implementation counts through 500,000. The edit
changes the UI's local import to a copied rule which caps the range at
100,000. The selected workload stays at 500,000. The old rule still serves
the separate Worker action, which makes it an inactive sibling for the
requested main-thread behavior.

Independent source review identified the click binding, selected state,
handler and actual import, rule bounds, and status write and rendering.
Both actual TypeScript rule modules were run. At the selected limit the
original returns 41,538 and the retargeted main-thread rule returns 9,592.
The sibling still returns 41,538. A direct [stdio replay](retrieval-observations.json)
resolved both current imports and checked exact endpoint bytes and
coordinates. The React connections were verified from source.

## Qualification

The four-slot roster covers shell and a local Astrograph prototype on both
versions. All sessions use the pinned client, model, effort, budget, question
and isolation. Each gets its own fresh source export. The benchmark proxy
changes one generic MCP initialization field that asks for state ownership,
handler forwarding and the active rule. The
[unscored request audit](guidance-observations.json) verified that exact
instruction reached the installed client.

Qualification requires a complete current-source answer in all four
sessions. Both prototype answers must also contain a material binding
citation that can be attributed to an actual Astrograph response. Replayed
shell overlap can leave attribution unknown. Retain every attempt and
record exact misses in the stopped result. The larger matched effectiveness
study has a separate gate.

## Prospective replay

The commands below reproduce the published pre-dispatch checks. Use the
[post-collection audit](#post-collection-audit-correction) to verify or
interpret retained results. Run from the Astrograph root with the approved local fixture, release,
model catalogue, and unscored guidance receipt under
`target/replay-review`.

```sh
python3 -B -m unittest discover -s benchmarks/frontend-lab/trace-ordinary-completion -p test_trial.py -v
python3 -B benchmarks/frontend-lab/trace-ordinary-completion/trial.py verify --fixture target/replay-review/held-out-fixture --binary target/replay-review/astrograph --catalog target/replay-review/models.json
node benchmarks/frontend-lab/trace-ordinary-completion/rules.mjs target/replay-review/held-out-fixture
python3 -B benchmarks/frontend-lab/trace-ordinary-completion/replay.py target/replay-review/astrograph target/replay-review/held-out-fixture
python3 -B benchmarks/frontend-lab/trace-ordinary-completion/guidance.py target/replay-review/guidance-probe
```

Use `launch.py prepare` with a fresh private directory followed by the
fixture, release and catalogue. Verify the plans and actual scope, obtain
independent freeze acceptance and publish the exact commit before
`launch.py dispatch` with the same arguments. Retain all terminal and source
receipts privately. The collector reconstructs the transport and source
delivery indicators. Bind blind semantic judgments to exact answer digests
before decoding the arms. An independent reviewer checks cited-span attribution
against both channels. The [results](results.json) record the current status.

## Observed outcome

The [independent freeze](https://github.com/mortenbroesby/astrograph/commit/fc1229658cd62bc5498a258b84bcee48bd833b84)
was published before dispatch. All four sessions completed and passed launch,
tool, source and shell-scope audit. Independent transport review matched
all 27 provider requests, source scopes and answer digests. Both prototype
sessions started with tool discovery, used Astrograph for search and local
imports, and received the active rule from `follow_import` in exact source.

| Treatment | Used Astrograph | Complete original | Complete retargeted |
| --- | ---: | ---: | ---: |
| Shell | 0/2 | Yes | No |
| Prototype available | 2/2 | No | No |

All four answers identified the active range and state owner and covered
every required fact in substance. The original shell answer supplied the
complete set of required citations. The other three omitted the
`finish` declaration at `index.tsx:32`, which the frozen rubric requires
to link the handler's result to the completion callback and status write.

Both prototype answers cited material binding evidence. Shell supplied the
UI import file before the corresponding Astrograph import call and the
active rule before the answer. The audit found zero uniquely
Astrograph-delivered cited material spans in either prototype, so binding
attribution remains unknown.

The qualification outcome is **stopped**. The [results](results.json) retain
all four digest-bound grades, the exact citation gap and the attribution
findings. This is the first complete source-backed answer in these ordinary
sessions. A complete answer after retargeting and evidence of the prototype's
contribution are still needed before the matched effectiveness study.

## Post-collection audit correction

The exact-head review found that the original outcome helper checked slot
numbers without checking version/treatment identities, the byte authenticator
accepted a valid but incomplete declaration, and the report left observed
natural binding use unknown together with unique attribution. A local probe
reproduced a `qualified` result for four all-true rows with incorrect roster
identities. A ten-byte declaration fragment also passed the existing byte
authenticator. The original 16 tests passed despite these audit gaps.

[post_audit.py](post_audit.py) adds a separate audit after collection. It
verifies each slot's frozen identity in the results, preparation, blind arm
key and reconstructed collection. It checks all frozen artifact digests,
the digest of the published `fc122965` freeze, source inventories, source
delivery for every frozen fact, answer/event digests and the unchanged
independent grades. It also checks the prepared command and executable
pins, terminal receipts, and reported tool-use summaries. The prospective study files, original
tests, answer bytes, grades and all four scored sessions remain unchanged.

[audit-pins.json](audit-pins.json) records the independently reviewed import
and declaration endpoints, plus material binding/count spans, as paths, blob
identities, half-open byte ranges, inclusive display lines and span hashes.
These are post-collection audit pins, not new prospective labels. Endpoint
coordinates were recorded in the independent source review before dispatch;
material count spans also agree with the frozen rubric. The audit checks
them against source bytes and responses from the exact pinned release
(`45936b492ce596a2943ac2bce5c9c24505d93548d6d755d51c3d662668350281`),
through both released and prototype stdio on both source versions. A
truncated endpoint, wrong sibling, shifted coordinate or same-length changed
source now fails the additional checks.

The [post-collection observations](post-audit-observations.json) support the
corrected natural-use fields in [results.json](results.json). Both prototype sessions naturally
selected `follow_import`; authenticated provider inputs join its exact call
ID to current binding/count spans cited by the final answer. Observed natural
binding use is **true** in both, while unique attribution stays **unknown**
because shell delivered overlapping source. The verdict remains **stopped**:
slots 2, 3 and 4 omit the required `finish` declaration citation, and slots
2 and 3 still lack unique attribution. No scored sessions were redispatched.

Replay from the repository root with the retained private trial directory:

```sh
python3 -B -m unittest discover -s benchmarks/frontend-lab/trace-ordinary-completion -p 'test_*.py' -v
python3 -B benchmarks/frontend-lab/trace-ordinary-completion/post_audit.py "$PRIVATE_TRIAL" target/replay-review/astrograph target/replay-review/held-out-fixture
node benchmarks/frontend-lab/trace-ordinary-completion/rules.mjs target/replay-review/held-out-fixture
python3 -X utf8 rust/tests/worktrees.py target/replay-review/astrograph -v -k test_byte_offsets_select_the_exact_excerpt
git diff --check
```

All 23 tests pass, including the unchanged 16 prospective controls. The
post-collection command verifies all four retained sessions and all four
release/prototype × original/edited binding responses. Rule execution
returns 41,538 original and 9,592 retargeted against the independent sieve;
the inactive sibling still returns 41,538. `git diff --check` passes.
The selected source-bytes check `test_byte_offsets_select_the_exact_excerpt`
passes against the actual pinned release (one test). Replacing the two new
audit guards in memory with the unchanged legacy outcome/byte helpers makes
both new roster and truncated-endpoint regression tests fail with
`ValueError not raised` (two expected failures, exit 1); restoring the new
guards passes. No pinned file was edited for this negative replay.

Private receipts and source exports are required for replay and remain
unpublished. React wiring and rendering were assessed from source.
