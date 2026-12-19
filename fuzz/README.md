# Configuration and range regression checks

Run from the repository root with rustup and a C++ compiler. The separate workspace and lockfile keep nightly dependencies out of the stable build.

```sh
rustup toolchain install nightly-2026-01-15 --profile minimal
cargo +nightly-2026-01-15 install cargo-fuzz --version 0.13.2 --locked
bash fuzz/smoke.sh
bash fuzz/negative.sh
```

The smoke script copies the original seeds to temporary directories. Each target runs 1,000 times with seed 947 and a five-second timeout per input. Coverage and generated cases may vary by platform.

- `config` takes up to 8,192 bytes of UTF-8. An in-memory reader supplies strict JSON to the local, inherited and workspace configuration checks. Invalid JSON, unsupported options and blanket rejection of valid inputs must be detected.
- `range` takes up to 8,200 bytes. The first two bytes select one-based inclusive lines. The rest holds UTF-8 source. A byte scan checks half-open endpoints, the 4,096-byte limit and complete-line retries. Keep these seeds binary to preserve CRLF.

The negative script shifts the endpoint in a disposable copy. It requires the specific coordinate assertion to fail on the Unicode seed and replays the same bytes with the original code.

For a failure, keep the input at the artifact path printed by cargo-fuzz. Replay it with the same revision and toolchain, replacing `range` with `config` when appropriate.

```sh
cargo +nightly-2026-01-15 fuzz run range PATH_TO_ARTIFACT -- -runs=1
```

Inspect artifacts before sharing them because they contain input data. A successful smoke run covers only a bounded sample.
