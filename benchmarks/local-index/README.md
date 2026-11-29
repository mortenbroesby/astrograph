# Worktree index baseline

Run from the project root with a release binary and local Git clones of Everyday Assistants and Zustand. The driver exports the pinned commit into a disposable checkout on every trial. An empty ASTROGRAPH_CACHE_DIR is shared across the two server processes in that trial. Implementations participating in the cache comparison must honor this directory.

```sh
python3 benchmarks/local-index/run.py /absolute/path/to/astrograph nemlig /path/to/everyday-assistants declarations
python3 benchmarks/local-index/run.py /absolute/path/to/astrograph zustand /path/to/zustand lexical
```

Run both modes on each corpus. Each trial performs four stdio calls in order. The first and third timings include process launch through response. The second asks a different question in the running server. The fourth queries a renamed declaration after an equal-length edit with its timestamp restored. The driver checks every cited slice and line coordinate against live source and checks the ordered hits and coverage against the frozen scan fingerprints. These fingerprints capture scanner behavior for differential testing. The existing independently labeled refactor trials measure relevance. The oracle is outside the target checkout.

## Scan measurements

Median elapsed seconds over five trials per row on a shared Intel Mac running macOS 13.7.8. OS disk caches were uncontrolled. Inputs and query order were pinned at 6c987e3a. The Rust release binary SHA-256 was e700ea0d1b3a24f003ece264a9efa7754322fd82694476e100580c691fadf233. Cache file sizes are logical bytes after server exit. Scan mode wrote zero bytes. Peak memory and parser invocation counts were unavailable. No model ran.

| Corpus and mode | Cold | Different query | Restart | After edit |
|---|---:|---:|---:|---:|
| Nemlig declarations | 1.064 | 1.249 | 1.178 | 0.976 |
| Nemlig lexical | 0.198 | 0.206 | 0.209 | 0.218 |
| Zustand declarations | 0.159 | 0.184 | 0.178 | 0.217 |
| Zustand lexical | 0.051 | 0.034 | 0.048 | 0.034 |

[Raw samples](baseline.json) · [Pinned inputs](protocol.json) · [Scan fingerprints](scan-oracle.json) · [Adoption criteria](../../openspec/changes/archive/2026-11-29-persistent-local-index/design.md)

## Dirty worktrees and recovery

Run the existing stdio gates against the built executable:

```sh
python3 rust/tests/worktrees.py target/debug/astrograph
python3 benchmarks/selected_stdio.py target/debug/astrograph
```

The declaration scenario compares complete protocol results with a cache-disabled scan after each mutation and independently checks expected live paths and excerpt bytes. Two linked checkouts search concurrently against one cache. Other cases cover a same-size edit with restored mtime, rename, delete, ignore changes and syntax repair. The selected-read scenario runs in both modes and checks stale handles, cross-process handle rejection and re-discovery.

The recovery fixture kills a separate SQLite writer after it deletes records inside an uncommitted exclusive transaction. It checks availability during contention and verifies the original row after rollback. A damaged database falls back to scanning. Removing the disposable database permits the next request to rebuild it. These tests cover process termination and logical corruption. Power-loss and filesystem durability remain unmeasured.

## Response-first lexical trial

Five paired trials per corpus alternated which release binary ran first. Each trial used the four stages, pinned inputs and exact scan oracle above. The candidate starts a single bounded population worker after flushing the first response. A normal shutdown waits for that worker. Times below are median seconds on the shared Intel Mac. The journey column is the median sum of the four foreground measurements per trial. Shutdown sums the two process exits per trial.

| Corpus | Implementation | Cold | Different | Restart | Edit | Journey | Shutdown |
|---|---|---:|---:|---:|---:|---:|---:|
| Nemlig | Scan | 0.251 | 0.247 | 0.281 | 0.270 | 1.273 | 0.002 |
| Nemlig | Lazy postings | 0.379 | 0.344 | 0.292 | 0.286 | 1.514 | 0.426 |
| Zustand | Scan | 0.074 | 0.040 | 0.075 | 0.037 | 0.224 | 0.001 |
| Zustand | Lazy postings | 0.077 | 0.058 | 0.076 | 0.045 | 0.261 | 0.085 |

All 80 responses matched the frozen ordered hits, coordinates, excerpts and coverage. Cache files occupied 1,900,544–1,912,832 bytes for Nemlig and 299,008–307,200 bytes for Zustand. Scan storage was zero. Peak RSS, model time and tokens were unavailable. Both median restart and foreground journey times missed the frozen adoption criteria on both corpora. Keep lexical persistence experimental and opt-in. Background work can overlap the second query. These measurements cannot isolate the cause of the observed cold timing difference.

The scan executable was built before lexical indexing (merged product revision e90d6255, SHA-256 85242aefd23b2329c6142c787c673d7a825c7d266e24c9668699b6e975051915). Candidate product revision c16b6b17 produced SHA-256 412abceb653b3a8c5d0aa948af23c5c15c6ec11232b3dd9e18bcb3d84adc51e2. Reproduce each corpus with the command below, substituting its name and repository path. The recorded run interleaved corpora per pair. Filesystem caches and other host activity were uncontrolled.

```sh
python3 benchmarks/local-index/run.py /path/to/candidate nemlig /path/to/everyday-assistants lexical --compare-with /path/to/scan --repeat 5
```

[Raw paired samples](lexical-pairs.json)

## Response-first declaration trial

On the same shared Intel Mac, five alternating pairs per corpus compared the original release scanner (SHA-256 e700ea0d1b3a24f003ece264a9efa7754322fd82694476e100580c691fadf233) with the response-first declaration implementation at 701d7db3 (binary SHA-256 93ef5a87855bca1257af0e737ac4588c008ff29a122a07ae1ae7b9834c832037). Reproduce with the paired command above using declarations as the mode. All 80 responses matched the scan fingerprints. Median seconds follow the lexical table's definitions.

| Corpus | Implementation | Cold | Different | Restart | Edit | Journey | Shutdown |
|---|---|---:|---:|---:|---:|---:|---:|
| Nemlig | Scan | 0.986 | 0.980 | 1.318 | 1.412 | 5.060 | 0.003 |
| Nemlig | Lazy declarations | 1.870 | 1.744 | 0.135 | 0.111 | 3.853 | 0.326 |
| Zustand | Scan | 0.165 | 0.167 | 0.199 | 0.163 | 0.719 | 0.002 |
| Zustand | Lazy declarations | 0.231 | 0.316 | 0.052 | 0.023 | 0.580 | 0.028 |

Fresh-process reuse and total foreground journey passed the timing criteria on both corpora. The cold and immediate second query were slower on both. Foreground searches still parse misses to validate syntax coverage. The worker may reparse retained snapshots after delivery. The trial measures elapsed time under shared load and does not isolate the cause of a difference. Keep activation opt-in pending the real-client journey.

A separate one-process measurement used macOS /usr/bin/time -l around the stdio executable with the first pinned query, five hits and 4,096-byte budget, followed by EOF. Each response matched the cold oracle. Peak RSS includes worker shutdown. Nemlig cold used 11,894,784 bytes, warm used 4,485,120 and scan used 8,900,608. Zustand cold used 9,314,304 bytes, warm used 3,702,784 and scan used 7,262,208. Warm processes reused all 132 and 33 eligible files respectively with zero foreground reparses. Removing the disposable cache between runs restored cold counts and identical output, rebuilding 651,264 and 131,072 bytes. These are individual resource observations.

[Raw paired timings, memory, disk and reset observations](declaration-pairs.json)

## Automatic activation trial

Five alternating release pairs used the pinned Nemlig inputs above. Both binaries used a disposable cache directory. The previous binary required this override to activate indexing. The candidate also reused declaration records it had already extracted in the foreground. A separate subprocess test exercises automatic platform-directory selection with no override.

| Mode | Implementation | Cold | Different | Restart | Edit | Journey |
|---|---|---:|---:|---:|---:|---:|
| Declarations | Previous indexed | 3.119 | 4.893 | 0.452 | 0.145 | 9.227 |
| Declarations | Automatic indexed | 3.553 | 3.542 | 0.112 | 0.328 | 7.723 |
| Lexical | Previous indexed | 0.306 | 0.331 | 0.209 | 0.251 | 1.147 |
| Lexical | Automatic indexed | 0.238 | 0.378 | 0.208 | 0.228 | 1.144 |

Values are median seconds under shared laptop load. All 80 responses matched the frozen oracle. The declaration journey was faster in this sample, while its cold and edit stages were slower. Lexical journey times were similar. These runs predate the final Unix cache-directory permission guard. They do not measure model tokens or end-to-end agent answers.

[Raw timings, binary identities, result fingerprints and storage](automatic-index-pairs.json)

## Equal-mode resource comparison (experimental)

`paired_resources.py` is a separate, versioned runner; the historical command above and its intervals are unchanged. It exports the pinned Zustand revision separately for every condition, fixes the mode and request settings, uses a private empty cache per condition and preserves that cache over the restart. It checks each response against live source bytes and the frozen scan fingerprint, including after the same-size, restored-mtime edit. It records failures and kills the process group on a response or shutdown deadline. Both conditions set `ASTROGRAPH_NO_CACHE=0`; other inherited environment and OS page caches must be controlled or disclosed by the operator.

On a macOS host with two independently built locked release binaries and a clone containing the pinned Zustand commit, retain both JSON outputs and the executable build provenance:

```sh
python3 -B benchmarks/local-index/paired_resources.py /path/to/baseline /path/to/candidate /path/to/zustand declarations --baseline-revision BASE_SHA --candidate-revision CANDIDATE_SHA --build-flags 'cargo build --release --locked' --host-activity 'describe concurrent activity' > paired.json
python3 -B benchmarks/local-index/paired_resources.py /path/to/candidate /path/to/candidate /path/to/zustand declarations --baseline-revision CANDIDATE_SHA --candidate-revision CANDIDATE_SHA --build-flags 'cargo build --release --locked' --host-activity 'describe concurrent activity' --control > collector-control.json
```

Each command defaults to four alternating AB/BA pairs. Use the full 40-character build commits for both revision arguments. The binary SHA-256 values identify the actual executables. Preserve the build commands with each run. The collector-overhead control checks for identical executable hashes and disables collection for its baseline. Each observation records 1/5/15-minute host load averages at entry and exit. The operator records other activity. These measurements cannot identify a particular competing process.

`seconds.cold_spawn` and `seconds.restart_spawn` measure process creation through return of Popen, including local pipe setup. Cold and restart request times start before spawn. Live follow-up and post-edit request times start immediately before sending the request. They stop on receipt of a complete response line. Only a response with valid current source bytes and the frozen hit/coverage fingerprint contributes a usable-evidence time. The corresponding `graded_seconds` includes sender-side parsing, source reads and the oracle check. Shutdown runs from closing stdin through process exit observation. Edit preparation is outside request intervals. Failures record the stage, raw receipt duration when available, and duration through cleanup. A failed pair is excluded from paired comparisons. These are scripted retrieval measurements.

The collector reaps each server PID with wait4. The two processes in each condition report independently under `cold` and `restart`. User and system CPU are seconds. Darwin reports ru_maxrss in bytes. Linux reports KiB, converted using 1024 bytes/KiB. The report retains the native RSS value and units. The kernel accounts for each waited process. Separate attribution to parsers, descendants or individual requests is unknown. Each condition uses the same polling interval of at most 1 ms to observe exit, including the control's waitpid path. Inspect the control's paired deltas to estimate collector overhead under the observed host load.

Replay either archived JSON report offline. The command checks the expected corpus, protocol, roster, oracle fingerprints, resource units, durations, and paired summaries. It prints raw-pair differences with contributing/excluded pair numbers, median and range. Exit 0 indicates all pairs passed, 1 preserves a recorded failure, and 2 identifies invalid report evidence. Raw observed timings cannot be independently recovered from hashes alone. Re-running the release binaries is a separate experiment.

```sh
python3 -B benchmarks/local-index/paired_resources.py --replay paired.json
python3 -B benchmarks/local-index/paired_resources.py --replay collector-control.json
python3 -B -m unittest discover -s tests -p test_paired_resources.py
```

[Reproduce the macOS release builds, paired trials and stale-answer control](resource-trials/README.md).
