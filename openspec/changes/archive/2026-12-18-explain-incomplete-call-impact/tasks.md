## 1. Distinguish missing evidence from absence

- [x] 1.1 Reproduce the [three public cases](https://github.com/mortenbroesby/astrograph/issues/897) on CLI and MCP renderings. Confirm complete absence, a cutoff before a recoverable caller and a cutoff after a verified local route.
- [x] 1.2 Report what remains unfinished and how to continue. Keep the two causes distinguishable when response truncation coincides with incomplete analysis. Verify minimum and exact byte bounds, escaping, route freshness and default behavior.
- [x] 1.3 Verify the public CLI and MCP operations and preserve the existing #735 controls.

## Merged Replay

- [x] 2.1 The #918 delivery owner builds the integrated squash with `cargo build --release --locked` and runs `python3 -B rust/tests/call_impact_pressure.py target/release/astrograph`. Require both caller orders, mixed routes at both depths, retained exact routes on interruption, restored defaults after an explicit retry and partial coverage at 2,001 files. Record results and the limits of public evidence on [#918](https://github.com/mortenbroesby/astrograph/issues/918).

[Integrated #925](https://github.com/mortenbroesby/astrograph/pull/925) at `14439184`. The [merged replay](https://github.com/mortenbroesby/astrograph/issues/918#issuecomment-7836634641) passed both caller orders, all four mixed-route cases at both depths, explicit recovery, restored defaults and the file limit on CLI and MCP. The public cases establish the response semantics. The cause of missing callers in the private checkout remains unknown.
