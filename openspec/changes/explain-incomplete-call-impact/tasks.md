## 1. Distinguish missing evidence from absence

- [ ] 1.1 Reproduce the [three public cases](https://github.com/mortenbroesby/astrograph/issues/897) on CLI and MCP renderings. Confirm complete absence, a cutoff before a recoverable caller and a cutoff after a verified local route.
- [ ] 1.2 Report what remains unfinished and how to continue. Keep the two causes distinguishable when response truncation coincides with incomplete analysis. Verify minimum and exact byte bounds, escaping, route freshness and default behavior.

- [ ] 1.3 Verify the public CLI and MCP operations and preserve the existing #735 controls.

## Merged Replay

- [ ] 2.1 The #918 delivery owner builds the integrated squash with `cargo build --release --locked` and runs `python3 -B rust/tests/call_impact_pressure.py target/release/astrograph`. Require both caller orders, mixed routes at both depths, retained exact routes on interruption, restored defaults after an explicit retry and partial coverage at 2,001 files. Record results and the limits of public evidence on [#918](https://github.com/mortenbroesby/astrograph/issues/918).
