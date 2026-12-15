# Automatic cleanup for a shared local index

A developer should be able to leave a worktree open, run several agents elsewhere and return to it without a surprise rebuild. Closing an agent should not erase a checkout. Old work should make room for new work without a maintenance command.

## What happens today

The [local store](../../../src/index.rs) bounds individual reads and the [writer](../../../src/search.rs) bounds batches. Neither sets a lifetime disk budget. [Reset](../../../src/repository_inventory.rs) changes the selected checkout's generation. It preserves sibling reuse and does not reclaim all historical rows. The [current guide](../../../docs/local-index.md) describes manual removal. The policy below is proposed for disposable local index data. It does not expire source, Git objects, explicit registrations, reset generations or independently prepared compiler inputs.

## Policy to test

1. **Track demand cheaply.** Record a coarse last successful foreground use per view or batch, including independent clients. Count explicit preparation as demand. Coalesce touches after delivery. A speculative prefetch, integrity scan or cleanup pass cannot make itself recent. A lost touch may affect ranking only. Unknown or suspicious timestamps get conservative treatment. Never use timestamps to verify code.
2. **Protect active work first.** Protect current requests, in-flight publication, live session views and their required parent snapshots and shared objects. Pin the version a reader actually opened. Track each client independently, including two agents on one root. Release on close. Recover abandoned ownership after a crash using process-owned locks or equivalent liveness checks. A quiet session or machine sleep alone cannot prove abandonment. If ownership is uncertain, defer destructive work and bound admission.
3. **Clean automatically under pressure.** Establish a finite default byte budget, a lower target and a grace period before implementation tuning. Charge shared objects once across eligible stores. Account separately for reusable pages, allocated files, temporary files and journals. After a successful write, at the next enabled open with outstanding pressure, or when protective ownership ends, schedule at most one bounded maintenance batch across processes. Continue automatically while useful work remains. No client needs to stay running just for cleanup.
4. **Prefer low-cost victims.** First retire abandoned partial writes and unreachable incompatible generations after checking reader safety. Under pressure reclaim speculative and long-idle unused data, then other eligible data in least-recently-used order with a deterministic tie break. Treat elapsed age as a ranking signal. Do not delete valid data solely because a date passed. Protect recently closed work with a grace period. If only recent inactive records remain and the budget would be exceeded, evict only enough to fit. If protected data alone prevents progress, defer new cache writes, report pressure and continue live retrieval.
5. **Respect dependencies.** With overlays, release the inactive view before collecting its now-unreachable objects. Retain anything needed by another protected view, even if the original branch was deleted. With a flat store, protect equivalent current dependencies. Revalidate eligibility, generation and ownership at commit. A newly active reader wins the race. Never unlink live database files. Preserve reset barriers so old data cannot reappear through generation zero.
6. **Bound storage work.** Limit rows, bytes, lock duration, retries and temporary space per pass. Reuse free pages before growing files. Measure bounded page reclamation when physical usage warrants it. A full rewrite on the foreground path risks stalls and requires spare disk. Busy readers, read-only media and insufficient space must allow retry without blocking the next answer. Disabled caching performs no maintenance.
7. **Make outcomes visible.** Keep a bounded, local summary of the last cleanup, trigger, reclaimed objects, reusable bytes, observed disk reduction and deferred work. Distinguish stale evidence, intentional reset, automatic eviction and unknown loss when known. A historical preparation receipt is not a guarantee of current residency. Preserve checkout identity and report when refill is needed. A miss rebuilds from checked source or uses the live path with truthful coverage. No manual reset is needed.

## Why simple age or LRU is insufficient

Exploratory simulation on the [two Frontend Lab revisions](../../../comparisons/worktree-indexing.md#four-alternatives-on-real-history), using the 365 distinct syntax payloads from the prototype. The main worktree pins its 336 objects on day zero. On day 31 a sibling ten commits behind uses its 330 distinct objects and closes. On day 32 main is still open. Shared keys take the later touch. Break recency ties by ascending binary key.

| Rule | Main misses | Sibling misses | Retained payload bytes |
|---|---:|---:|---:|
| Expire after 30 days even without pressure | 35 | 0 | 348,190 |
| No pressure, age only ranks | 0 | 0 | 404,405 |
| Plain LRU to lower target | 37 | 2 | 345,578 |
| Protect main, pursue lower target | 0 | 29 | 359,616 |
| Protect main, stop once recent data fits | 0 | 13 | 383,902 |
| Both protected, defer growth | 0 | 0 | 404,405 |

The artificial upper bound is 384,184 bytes (95% of initial payload), with a lower target of 345,765 bytes. The target is below the active set. Chasing it would discard all 29 private sibling objects and still fail. Stopping at the upper bound saved 16. With both views pinned, report the 20,221-byte excess and postpone new storage. These are counts of absent records on hypothetical return, not missing developer answers. The test deliberately stresses overlapping histories. It establishes no production size or age default.

In two fresh scratch SQLite databases, deleting the same 29 inactive payloads yielded 16 free pages each. The ordinary database remained 770,048 bytes. The database initialized for incremental reclamation shrank from 774,144 to 708,608 bytes after up to 32 calls of eight pages. All remaining keys and bytes matched. These are separate scratch layouts, not an upgrade prescription for active databases.

## Acceptance before enabling cleanup

- Freeze byte thresholds, grace, work bounds and allowed rebuild cost from measured multi-repository usage. Compare pressure-only LRU, age-only and protected cleanup over quiet periods, churn and an independently chosen held-out history. Include agent startup cost and time to the first verified answer after returning.
- Drive a fake clock through rollback, forward jumps, sleep and multiple missed touches. Race a cleanup pass against reset, publication, worktree replacement and the last of six clients leaving. Kill the cleaner mid-pass. Prove no live dependency is lost, abandoned work becomes reclaimable, and a restored-time edit is read exactly.
- Measure database and journal bytes on disk during sustained growth, deletion and refill. Prove convergence or a bounded, reported deferral while protected, followed by automatic recovery. Test without a daemon. An optional coordinator must preserve the same policy.
