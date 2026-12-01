# Answer coverage diagnostic

This diagnostic holds the verified source and user question constant and
changes only excerpt order. In the [held-out qualification](../trace-evidence-handoff/README.md#observed-outcome),
the first prototype received the source for every required fact. Its answer
left ownership and forwarding implicit. The source-order and causal-order
conditions test whether presentation helps Codex complete that explanation.

## Frozen source and protocol

[freeze.json](freeze.json) pins the unchanged Merge Bouncer question, answer
format, ten required facts, both complete export inventories and the active
source blobs. The two conditions use the same twelve nonoverlapping blocks for
each version. Each block contains a path, line range and exact source text.
Source order lists the UI file before the active rule and orders each file by
line. Causal order starts at the control and follows the state through its
handler and rule to the clock display. Block identifiers stay in the freeze.

Independent source review checked every required fact against each exact
packet and the old rubric. The narrative and source policy remain in the
[held-out source record](../trace-evidence-handoff/README.md#held-out-source-and-frozen-plan).
Packets and provider traces stay private. Published hashes, path/line
coordinates and half-open byte ranges support replay against the local inputs.

| Source version | Attempts | Evidence in each order |
| --- | ---: | ---: |
| Original | 2 | 2,828 UTF-8 bytes |
| Retargeted | 2 | 2,861 UTF-8 bytes |

All four slots use the pinned client and model, low reasoning, a fresh empty
workdir and a 100-second deadline. One unscored installed-client transport
probe confirmed that the neutral developer input and separate user question
reach the provider and that zero tools are offered. The exact tool configuration
uses the nested enable fields covered by the [Codex configuration tests](https://github.com/openai/codex/blob/main/codex-rs/core/src/config/config_tests.rs).
Each scored request still needs the actual trace audit.

## Replay

Run from the Astrograph root with the local source fixture, pinned client
and pinned model catalogue staged under `target/replay-review`.

```sh
python3 -B -m unittest discover -s benchmarks/frontend-lab/trace-answer-coverage -p test_trial.py -v
python3 -B benchmarks/frontend-lab/trace-answer-coverage/trial.py verify target/replay-review/held-out-fixture
python3 -B benchmarks/frontend-lab/trace-answer-coverage/trial.py prepare target/replay-review/held-out-fixture --private PRIVATE_ROOT
python3 -B benchmarks/frontend-lab/trace-answer-coverage/dispatch.py target/replay-review/held-out-fixture PRIVATE_ROOT
```

Obtain exact independent freeze acceptance and publish the commit before
dispatch. Dispatch validates every prepared plan against the committed
freeze, checks the empty workdirs and records each terminal attempt once.
The installed client uses a private profile and the existing authentication.
Keep the inputs, provider transcript and final answer bytes private.

Audit each actual provider request with `trial.py audit`, the fixture,
`--trace`, `--variant`, `--order` and the slot's `--workdir`. The auditor
checks the precise packet, question, fresh request and model settings, and
rejects offered tools or calls. Compare ordinary context hashes across slots.
Bind blind semantic decisions to exact answer digests before charting the
conditions. The reviewer maps complete causal claims and identifies any
unsupported claims. The grader checks those decisions against the excerpt
coordinates. A malformed answer or failed request remains in the roster.

[results.json](results.json) records the current result. The diagnostic has
one attempt per cell. Its output informs the next ordinary-Codex test.
Product effectiveness requires a fresh ordinary qualification and a separate
matched comparison.

## Observed contrast

Four sessions completed after the
[published independent freeze](https://github.com/mortenbroesby/astrograph/commit/6aabb3ffd376a4a99a3f26b7cf764a5039839abb).
The independent audit verified one fresh request per cell, identical ordinary
context and model settings, the exact assigned excerpt order, and zero tool
offers or calls. Blind review checked all four exact answer digests.

| Source version | Source order | Causal order |
| --- | ---: | ---: |
| Original | 2/10 required facts | 5/10 required facts |
| Retargeted | 3/10 required facts | 5/10 required facts |

All four correctly identified the active clock increment. The four complete
trace counts were zero. Every answer omitted the hook's round ownership, the
returned handler, its forwarding into the component, the active import
binding, and the current-round handoff to the display. Those links were
available in both evidence orders. The observed partial-coverage improvement
is based on one attempt per cell.

The [results](results.json) retain the source-support decisions and every
terminal receipt digest. The next ordinary-Codex test needs to make state
ownership and forwarding explicit in the final answer on a fresh,
independently labeled interaction. This diagnostic leaves the full story and
matched effectiveness comparison open.
