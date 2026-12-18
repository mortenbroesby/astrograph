## 1. Complete caller discovery

- [x] 1.1 Reproduce skipped and unresolved inputs on a public synthetic workspace. Exercise top-level overloads, direct and explicitly forwarded callers, references, verified paths and live edits.
- [x] 1.2 Extend the bounded default, preserve independent limits and produce actionable partial coverage across CLI and MCP.
- [x] 1.3 Run the exact-head Rust and product suites with a real cutoff control and a complete no-match control. Obtain independent review.

## Merged Replay

- [x] 2.1 The #891 delivery owner builds the integrated squash with cargo build --release --locked and runs python3 -B rust/tests/call_impact_pressure.py target/release/astrograph. Require #735 early and late caller controls, mixed routes, explicit visit policy isolation and truthful file-limit results.
- [x] 2.2 The same owner repeats the synthetic monorepo regression on the merged binary, records public results and limitations on #891 and updates its backlog disposition. No claim about the private snapshot.

[PR #951](https://github.com/mortenbroesby/astrograph/pull/951) passed independent review and [hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/50406352364) at fe4446b2. The [merged replay](https://github.com/mortenbroesby/astrograph/issues/891#issuecomment-7856248013) passed on 23ea9ed8. The heaviest corpus still reached the bounded default, retained its verified caller and completed with an explicit retry. The original private checkout remains untested.
