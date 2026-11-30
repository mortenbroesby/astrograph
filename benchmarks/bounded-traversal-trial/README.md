# Bounded projector import diagnostic

At execution base `d3efda1e010a53bd11956412a8273906746848ee`, two targeted
`follow_import` calls recover both projector bindings on each pinned tree.
The benchmark-local composed response preserves the same four endpoints,
but **fails the delivered-byte improvement gate**. Defer a client composition
trial. Only the modeled outer round trips fall from two to one; no production
composition operation was added.

## Replay and evidence

From the repository root, with the controller-prepared, read-only inputs:

```sh
python3 -B benchmarks/bounded-traversal-trial/trial.py target/replay-review/astrograph target/replay-review/projector-fixture
python3 -B -m unittest discover -s benchmarks/bounded-traversal-trial -p test_trial.py -v
python3 -B rust/tests/worktrees.py target/replay-review/astrograph -v -k test_serialized_result_budget
python3 -B benchmarks/selected_stdio.py target/replay-review/astrograph
```

For read-only replay, prepare the cycle fixture in advance with these two files.

```sh
mkdir -p target/replay-review/cycle-fixture
printf '%s\n' "import { b } from './b';" 'export function a() { return 1; }' > target/replay-review/cycle-fixture/a.ts
printf '%s\n' "import { a } from './a';" 'export function b() { return 2; }' > target/replay-review/cycle-fixture/b.ts
```

```sh
python3 -B benchmarks/bounded-traversal-trial/trial.py target/replay-review/astrograph target/replay-review/projector-fixture --prepared-controls target/replay-review/cycle-fixture
```

The focused commands passed. The checker has ten tests. The prepared replay
also passed with network and filesystem writes denied, except access to
`/dev/null` for Git. `results.jsonl` records the tool output, exact source
coordinates, content hashes, budget controls and decision. The trial changes
the benchmark and its tracking records.

The initial, deliberately failing example fetched the same two original-tree
imports, summed the compact result sizes and asserted that wrapping the results
in an array reduced bytes. It exited 1: **1,423 → 1,426 bytes**. Its observation
is retained in `failing-example.json`. Reproduce the failed byte assertion from
that retained observation with:

```sh
python3 -B -c 'import json; d=json.load(open("benchmarks/bounded-traversal-trial/failing-example.json")); assert d["batch_bytes"] < d["individual_bytes"], "array batching adds bytes"'
```

## Frozen inputs and accounting

The manifest records the native binary SHA-256
`d0565efc255a1f3601437b49c150169430ff4441a5b3338cecf9488978360111`,
Frontend Lab revision `1f7ac856af8054cdc1fedd9a9d54637fb2415771`, label
checksum, platform and Python version. The controller's local-input note says
the binary's Rust/Cargo inputs match `6ca1d224`; this run authenticates the
binary bytes, not its build provenance or profile. Both arms use that same
file. Every labeled file's Git blob and each tree's HEAD are checked before
retrieval against the [independent labels](../../openspec/changes/trace-frontend-behavior/projector-trace-labels.md).
The prepared trees are not modified. To supply these inputs elsewhere, use the
existing behavior-trace preparation procedure, retain its original/edited
worktrees, and pass their parent directory to this script. Preparation and its
exhaustive replay are excluded from this measurement.

Both arms start with the supplied, already located import sites, in this order:

1. `demos/birthday-house/inspection.tsx`, `beamDistance`.
2. `demos/birthday-house/use-house-round.ts`, `act`.

Each arm uses a fresh stdio server with caching disabled, depth 1, at most two
underlying operations, 8,192 bytes per tool result, and separate cumulative
ceilings of 16,384 inspected and 16,384 delivered bytes. The tight treatment
keeps the depth and work caps but uses 512 per result and 1,024 for each
cumulative ceiling. These constants precede the runs in the source and
manifest. Pre-call reservation stops work when a complete per-call allowance
cannot fit the remaining inspection budget. A delivery overflow omits the
entire binding and reports truncation, rather than publishing one endpoint.
The checker exercises an exact delivery fit and one byte less.

Inspected bytes count compact UTF-8 JSON serialization of the complete MCP
`result` object, including escaped text and metadata. Individual delivered
bytes use that same representation. Composed delivered bytes count the entire
proposed evidence-table response, including provenance, bindings and all empty
or populated status fields. JSON-RPC framing, requests, inventory, setup and
grader disk reads are excluded from both arms. Raw results from the arms are
asserted equal; the candidate does not inspect fewer tool-result bytes.

Composition interns sources by (path-keyed checkout identity, relative path,
Git blob), then excerpts by (source identity, start byte, end byte). The opaque
checkout identity is SHA-256 of the resolved root path; it has fixed wire size
and prevents sibling checkouts sharing evidence. Each row is verified against
live bytes and inclusive display lines before publication. The independent
grader additionally requires the pinned path, blob and exact binding span.
Identical excerpt bytes alone cannot identify the correct binding.

## Results

| Tree | Verified bindings / endpoints | Exact source bytes | Individual delivered | Composed delivered | Inspected per arm | Operations per arm | Modeled trips individual / composed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Original | 2 / 4 | 642 | 1,423 | 1,870 | 1,423 | 2 | 2 / 1 |
| Edited | 2 / 4 | 662 | 1,463 | 1,900 | 1,463 | 2 | 2 / 1 |

The imports retarget from `game.ts` to `projector-game.ts`, and the returned
`beamDistance` changes its horizontal target from 1 to 2. The reducer endpoint
is byte-identical across the two modules, so its path identity is essential.
Normal runs have no failures, unresolved edges, cycles, partial coverage or
truncation. There are four distinct excerpts and three source files in each
tree; these two seeds share no identical source spans to deduplicate. The
composed format adds provenance and explicit status metadata absent from the
ordinary result. This is a negative result for this representation and slice,
not proof that every composition format must increase bytes.

The developer action now exercised is obtaining verified source for the two
local imports directly, before and after the retarget. This targeted baseline
needs two operations; the earlier 672/643-call trace covered the whole behavior
and is **not** an equal-coverage comparator. The delivery comparison above
holds exact evidence fixed instead. A real composed tool could model one
outer call, but the diagnostic itself still makes two existing tool calls.

The two import labels are fully covered. Destination declarations begin after
the seven-byte `export ` prefix in the complete-line Distance and Attic action
labels. We grade exact declaration endpoints and do not claim four full label
spans or a complete behavior trace. Eight labeled spans remain outside this
slice:

- Release and miss flag.
- Status renders feedback from the game and miss flag.
- Feedback branches.
- Dispatch and next state.
- Same-room commit.
- Reveal and preserved dials.
- Round provides perform.
- Inspection receives perform.

## Negative controls and remaining work

The tight cap returns zero bindings in both arms on both trees. Each arm
inspects 268 bytes in two operations; individual delivery is 268 bytes and
composition is 479. Both tool results explicitly say `budget_truncated` and
`unresolved`; the response preserves these as distinct fields. Fallback is to
retrieve the missing bindings with a larger cap. Full-cap binding retrieval
needs no fallback, but answering the whole behavior question still requires
the eight other spans and the complete surrounding decisions.

Regrading original evidence in the edited tree rejects both bindings. Replacing
the edited destination with the retained `game.ts` sibling also rejects both.
The wrong `act` endpoint passes the live-byte check because its excerpt is
unchanged; the pinned binding identity still rejects it. This is the strongest
counterexample to accepting plausible or even byte-correct sibling evidence.

A separate disposable fixture exercises two actual, unambiguous imports whose
modules form a cycle. Both edges are retained, the cycle is reported, and no
next-hop expansion occurs. This detects module cycles among supplied edges;
it does not discover unsupplied cycles. An absent binding and duplicate import
sites both produce `unresolved: import not uniquely found` through the shipped
resolver. Its ambiguity distinction is unavailable. The composed schema's
separate ambiguous status and partial-coverage flag are exercised only with
scripted adapter observations; no production ambiguity or partial-enumeration
capability is claimed. Unicode/CRLF, a shifted coordinate, same-length stale
bytes, deduplication, work/depth/inspection ceilings and path escape also have
checker controls.

Actual friction: JCodeMunch tools were unavailable in this worker's tool
inventory, so known benchmark paths and local native searches supplied the
evidence. The first exploratory search assumed obsolete Rust file paths and
found none; the existing Python replay and provided inputs were sufficient.
The deliberate array-batching byte assertion failed as recorded. The shipped
resolver's missing/non-unique collapse limits destination classification. No
network, build or authentication failure occurred; no product rebuild was
needed. These observations stay here because the contract excludes the shared
friction directory.

Confidence is **90%** that this delivers the diagnostic outcome: the intended
local binding action is exercised on pinned original/edited sources, equal
coverage and bounded work are checked, and the negative byte result is retained.
The consequential assumption is that these two supplied imports offer reusable
evidence worth composing. They have no identical spans, and the candidate
delivers more bytes. A held-out workload with repeated spans or a measured
client interaction cost could change the decision. There is no measured token,
latency, model-turn, natural adoption or whole-answer benefit, no multi-hop
chain, and no runtime UI execution. Client trials need separate justification
and controller review; the formal grounded-client baseline remains separate.
