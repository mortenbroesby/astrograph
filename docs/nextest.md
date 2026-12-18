# Optional isolated Rust tests

The normal checks in [development.md](development.md) remain required. Nextest runs each test in a separate process. Use this optional comparison to investigate isolation or concurrency. It does not run doctests, so keep `cargo test --locked` (and its applicable doctests). The Python, benchmark and controller gates remain unchanged.

Install **cargo-nextest 0.9.154** for your host from the [pinned release](https://github.com/nextest-rs/nextest/releases/tag/cargo-nextest-0.9.154), following its installation instructions. Confirm `cargo nextest --version` before running. The CI branch opt-in downloads the pinned x86_64 Linux archive and checks its SHA-256. Use Rust/Cargo 1.90.0, the repository's declared minimum, and the checked-in lockfile. From the repository root run the following commands.

```sh
python3 -B engineering/nextest/compare.py
# For a single isolated run after comparing inventory:
cargo nextest run --locked --no-fail-fast --no-tests=fail -j 4
```

The comparison builds the same default locked Cargo test targets, compares every binary and test identity including ignored status, rejects empty or different inventories, checks a disposable failing test, and runs two warm samples per route at 2 and 4 threads in ABBA order. Cargo's test threads are per binary while nextest's are global, so the numbers describe these actual developer commands with different scheduling. Ignored tests are inventoried but not run by either default command. A changed target selection or custom test harness requires rechecking the inventory mechanism. The elapsed time includes Cargo startup and does not measure a clean build. Run on a quiet host, capture the complete output and revision, and repeat before drawing conclusions.

For hosted comparison, open a PR from a branch beginning `codex/nextest-`. The existing Rust job retains its ordinary gates and then runs the comparison. The job log includes the candidate revision, inventory, negative controls, intentional failure diagnostic and timed runs. Other branches do not install or run nextest. Exact-head hosted evidence is required before accepting this delivery.

## Local observation

On 2026-12-19, the comparison ran against source revision `d511022816755ba02e3721793772185953fd461f` with the comparison script uncommitted. The Rust source and lockfile were unchanged. The host ran macOS 13.7.8 on x86_64 with four reported CPUs and rustc 1.90.0, cargo 1.90.0, cargo-nextest 0.9.154 (`9849ad241`). After the inventory build, `python3 -B engineering/nextest/compare.py` passed. It matched 134 unit, 12 cache and 8 CLI tests, all non-ignored. Both empty and mismatched inventory controls were rejected. The disposable `intentional_failure` printed `nextest diagnostic 945` and exited 100. The control checked and retained that nonzero status.

| Threads | Cargo seconds (two warm runs) | Nextest seconds (two warm runs) |
| --- | --- | --- |
| 2 | 34.182, 33.936 | 40.265, 41.254 |
| 4 | 24.468, 27.110 | 29.653, 39.414 |

Every measured command exited zero. Start with four threads on this host. Both runners finished faster with four threads than with two. Nextest was slower than Cargo and varied substantially. Use the hosted comparison to measure CI separately.
