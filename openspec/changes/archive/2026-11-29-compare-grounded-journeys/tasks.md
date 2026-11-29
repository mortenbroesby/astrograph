## 1. Comparison gate

- [x] 1.1 Freeze workload roster and decision policy. Characterize identical, incomparable, missing and forged inputs through the public command.
- [x] 1.2 Verify evidence and quality pairwise, recompute all-attempt costs and produce a versioned decision with null/reason handling.
- [x] 1.3 Exercise the 25%-cheaper wrong-path candidate and a pass/fail swap through the deterministic test suite. Publish commands and distinguish synthetic data from measured durations.
- [x] 1.4 Reproduce the decisions independently on the exact head. Document the tiers for controlled performance and live-agent evidence.

Independent verification accepted candidate `0455e591136b0ed34c9489ec23b1c7d1c163ea4e` in [PR #264](https://github.com/mortenbroesby/astrograph/pull/264). The baseline exited 0. The cheaper wrong-path and pass/fail swap controls exited 1. The omitted failure exited 2. The swap retained one Copilot integrity success while losing trial 1 and gaining trial 2. The [benchmark guide](../../../../benchmarks/README.md) documents reproducible commands and the controlled-host and real-agent tiers. [Exact-head CI](https://github.com/mortenbroesby/astrograph/actions/runs/46257397773)
