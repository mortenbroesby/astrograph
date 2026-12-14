## 1. Candidate

- [ ] 1.1 Check the default on inert files and retain exact live evidence, alias and indirect callers.
- [ ] 1.2 Implement per-request CLI and MCP visit policy and document remaining limits.
- [ ] 1.3 Test genuine exhaustion, partial reporting, invalid inputs, request isolation and independent limits. Verify the candidate with hosted Rust and repository checks.

## Merged replay

- [ ] The #735 delivery owner will build the actual squash with `cargo build --release --locked` and run `python3 -B rust/tests/call_impact_pressure.py target/release/astrograph`. Record the SHA and results here. Require the exact caller in the small control and both orders of the 1,602-file fixture, truthful default exhaustion under meaningful pressure and recovery with uncapped visits through CLI and persistent MCP. Check independent limits before closing this item.
