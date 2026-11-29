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
