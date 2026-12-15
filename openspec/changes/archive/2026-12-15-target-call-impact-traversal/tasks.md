## 1. Candidate

- [x] 1.1 Check the default on inert files and retain exact live evidence, alias and indirect callers.
- [x] 1.2 Implement per-request CLI and MCP visit policy and document remaining limits.
- [x] 1.3 Test genuine exhaustion, partial reporting, invalid inputs, request isolation and independent limits. Verify the candidate with hosted Rust and repository checks.

[PR #756](https://github.com/mortenbroesby/astrograph/pull/756) passed [hosted checks](https://github.com/mortenbroesby/astrograph/actions/runs/49413852349/attempts/2) and independent read-only verification on `143938069dece31036b6ab3559763485842ff02e`. The pre-change binary missed the late caller. The release replay recovered both orders. The linked checkout test preserved aliases, indirect calls and exact evidence.

## Merged replay

- [x] The #735 delivery owner ran `cargo build --release --locked` and `python3 -B rust/tests/call_impact_pressure.py target/release/astrograph` on [the integrated squash](https://github.com/mortenbroesby/astrograph/commit/96b9855184d9e5b73db9caeb77e7bbfeafb16cc6). The release executable matched the reviewed build with SHA-256 `17d740f9fffc96cbb9929d848bb208d31a19ffe196fdf71d3a58d34005c0d3be`.

CLI and persistent MCP returned complete supported coverage in the small control and both 1,602-file orders. Each recovered the sole caller in `caller.ts` or `0000-caller.ts`, the exact `target()` call at bytes [68, 76), and both declarations. Adding a local function per noise file produced partial coverage with AST exhaustion. Unlimited visits recovered the caller on both surfaces. Omitted and false MCP options restored the default in the same process. Both surfaces remained partial at 2,001 eligible files.

The separate field report of 532 unresolved relationships remains open in the #458 backlog.
