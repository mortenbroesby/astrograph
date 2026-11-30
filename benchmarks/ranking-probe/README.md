# Does an exact expression help an agent reach the right source?

This experiment uses the Astrograph 2.1.0 release at 6ca1d224 as its control. The candidate gives a passage containing the exact case-sensitive query precedence over other lexical passages if the query contains a dot, opening parenthesis or opening bracket. The existing lexical score breaks ties. The candidate preserves the five-result budget and the existing scoped occurrence behavior.

## Hono regression cases

The original exploratory study selected three source targets in a clean [Hono v4.6.10 checkout](https://github.com/honojs/hono/tree/d4052153d8085bb33f48a76c3a113ceccb33c5cd). Hono is published by Yusuke Wada and the Hono contributors under the [MIT license at the measured revision](https://github.com/honojs/hono/blob/d4052153d8085bb33f48a76c3a113ceccb33c5cd/LICENSE). The runner reads an unmodified local checkout. The stored observations contain case labels, paths, coordinates, measurements and verdicts. Each hit has to cover the labeled line, with its bytes and coordinates verified against disk. Two lexical queries target the routing decision and the middleware call that advances the chain. A path-scoped query seeks four textual uses of compose in the base handler, including its import and a comment. A second run varies only the scoped limit. The binary and the caller's requested limit therefore vary independently.

| Binary and scoped limit | Middleware | Routing | Scoped use lines |
| --- | ---: | ---: | ---: |
| Release, 5 | 0/1 | 0/1 | 3/4 |
| Release, 10 | 0/1 | 0/1 | 4/4 |
| Candidate, 5 | 1/1 | 1/1 | 3/4 |
| Candidate, 10 | 1/1 | 1/1 | 4/4 |

The two lexical targets each entered the top five. Their serialized result sizes grew from 2,600 to 2,628 bytes and from 2,249 to 2,488 bytes respectively. Increasing the scoped limit returned the fourth use on both binaries and grew the response from 2,659 to 3,746 bytes. The local Hono observations are tuning evidence. Single Hono request times include machine and startup variation.

## Transfer and journey checks

A separate reviewer selected one source line in each of three other Frontend Lab demos before running the candidate. Each query uses that line's exact expression. Both binaries ranked all three first and returned the same number of bytes. This replication is limited by the baseline already achieving full coverage.

Birthday House uses the existing benchmark's generated original and edited worktrees, twelve frozen source labels and two checked import edges. Every trial starts a fresh stdio process, with persistence disabled. Four blocks alternate tree and binary order. Whole-snapshot time includes fixture verification, process lifecycle, retrieval, decoding and grading. The stale-source control grades the original rows against the edited tree. All raw observations are in [results](results).

Across all sixteen snapshots the scorer accepted every required span and edge. Each binary used 672 calls and 1,040,437 result bytes on the original tree, and 643 calls and 1,040,879 result bytes on the edited tree. Median whole-snapshot times were 6.340 s (base) and 6.517 s (candidate) on the original, and 5.827 s and 5.819 s on the edited tree. The trace starts from behavior words and uses occurrence and import operations for later hops. This exact-expression preference did not reduce its work.

**Decision:** prefer exact expressions in production lexical search for the demonstrated lookup task. Within the existing eligible passages, a case-sensitive literal match ranks ahead of token-only matches when the input contains a dot, opening parenthesis or opening bracket. Ordinary word queries retain their existing ranking. The [release-era candidate](https://github.com/mortenbroesby/astrograph/commit/826cd5fe5c4fa83e12a196946e0e3e5bed849880) preserves the implementation used for the original comparison.

The observed benefit is finding the implementation when the caller already knows an expression. The application trace showed identical work. Searches by behavior description and scoped occurrence searches still need their own evidence. Timings came from a shared Intel Mac. They cannot establish a latency win.

## SDK verification

The current SDK-based base (f696d3d7) and candidate (3fe3712b) repeated the five-hit Hono check with locked release builds and the current stdio handshake. The two exact expressions went from zero to two targets recovered, while both binaries returned three of the four scoped-use anchors. See the [SDK base](results/sdk-base-5.json) and [SDK candidate](results/sdk-candidate-5.json) observations. The same builds returned identical canonical response JSON for each of five plain lexical queries: “router route handler”, “middleware”, “error exception”, “request response” and “param bind”. These checks used the clean pinned checkout, five hits and an 8,192-byte response budget.

## Reproduce

Build the control at `6ca1d224` and the candidate at `826cd5fe` in separate checkouts using Rust 1.90.0 and `cargo build --release --locked --bin astrograph`. Run the following commands from the **candidate checkout** to use the same release-era stdio client and source grader as the original collection. For a new historical transfer run, copy this PR’s updated `transfer.py` and `report.py` into that checkout’s `benchmarks/ranking-probe/` directory so every observation records the executable hash. To summarize and verify the saved observations on current main, run `python3 -B benchmarks/ranking-probe/report.py benchmarks/ranking-probe/results/trace.jsonl --transfer benchmarks/ranking-probe/results/transfer.jsonl` from the repository root. Supply a clean, pinned Hono checkout and a local Frontend Lab repository containing 1f7ac856af8054cdc1fedd9a9d54637fb2415771. From this directory:

```sh
python3 -B check.py "$base" "$hono"
python3 -B check.py "$candidate" "$hono" --scope-limit 10
python3 -B transfer.py "$base" "$candidate" "$frontend_lab" > fresh-transfer.jsonl
python3 -B trace.py "$base" "$candidate" "$frontend_lab" fresh.jsonl
python3 -B report.py fresh.jsonl --transfer fresh-transfer.jsonl
```

The check exits 1 if any labeled location is missing. To inspect the two changes independently, run both binaries at both scoped limits. The trace collector requires a new output file and the reporter rejects missing blocks or ungrounded traces.
