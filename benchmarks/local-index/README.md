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

[Raw samples](baseline.json) · [Pinned inputs](protocol.json) · [Scan fingerprints](scan-oracle.json) · [Adoption criteria](../../openspec/changes/persistent-local-index/design.md)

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
