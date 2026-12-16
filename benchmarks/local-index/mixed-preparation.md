# What if agents start reading during preparation?

**Prepare once before a planned burst of work. Keep live requests independent.** On the merged [grouped writer](prepared-edits.md#merged-preparation-replay), starting a writer alongside readers left extra gaps in every one of 24 trials. All registrations succeeded. All readers returned exact current answers, including the edited checkout. A selectable root and correct answers alone would have hidden the lost writes.

## Three linked roots

Use `e951a20c5ac8934cda575f87fd9005730f1e1f0f` with the unchanged #800 release, Intel macOS 13.7.8, Rust 1.90 and the [pinned projects and labels](prepared-edits.md#repeat-the-comparison). Commit the complete export locally and create two detached linked siblings. Start one or two persistent stdio MCP sessions per root. Every history starts with an empty private store and fresh processes. Enable `ASTROGRAPH_INDEX_STATS=1`. Issue the same exact declaration lookup in all clients. Wait for every reply, edit only the second root with size and timestamp restored, repeat in every client, then restore and repeat. Keep source fixed during each request. Require byte-identical replies to the release control, including partial coverage. Independently check lines, paths, byte ranges and excerpts against each local file. All 1,620 timed answers matched.

Compare five routes. C starts cold with a shared cache. M launches one explicit writer on the first root concurrently with the clients. S finishes that preparation before starting the clients. I gives each reader its own store. L disables caching. Run CMSIL, MSILC, SILCM, ILCMS, LCMSI and LISMC sequentially. Alternate both project and client count order starting with Frontend Lab and three clients. The first round includes any initial preparation wait, process launch, initialization and the last original reply. Total adds the last response in each further round and shutdown, including any outstanding writer. Exclude grading, fixture edits and the separate registration check. Record per-client times, CPU, peak per-process RSS and final aggregate store. Limit each operation to 30 seconds, each process and final aggregate store to 1 GiB. Keep every pair. OS caches are uncontrolled.

Median group time in milliseconds, including setup and shutdown.

| Project | Clients | Cold shared | Concurrent writer | Prepare first | Isolated | Live |
|---|---:|---:|---:|---:|---:|---:|
| Frontend Lab | 3 | 1,500 | 1,239 | 873 | 1,913 | 1,299 |
| Frontend Lab | 6 | 2,733 | 1,948 | 1,157 | 3,725 | 2,613 |
| eShop | 3 | 1,935 | 1,564 | 1,208 | 2,674 | 1,735 |
| eShop | 6 | 3,740 | 3,030 | 1,710 | 4,889 | 3,276 |

Preparing first saved 37.5–57.8% of paired total time over cold sharing. It also delayed the first round by 36.8% and 44.5% at three clients. At six clients it improved that round by 12.0% and 4.4%. Neither writer schedule clears the default policy gate across both widths and both projects. Require paired median total savings of 15% and 20 ms, five wins in six, no more than 10% first-round slowdown, no extra gaps and no lost registration. Avoid making a foreground caller wait for a mandatory preparation.

| Project | Clients | Unprepared with concurrent writer, range | Prepare first | Foreground parses, cold → prepared first |
|---|---:|---:|---:|---:|
| Frontend Lab | 3 | 22–86 | 6 | 2,542 → 33.5 |
| Frontend Lab | 6 | 86–150 | 6 | 4,760 → 74 |
| eShop | 3 | 66–130 | 2 | 4,174.5 → 18 |
| eShop | 6 | 99–179 | 2 | 8,304 → 31 |

Parse counts are median foreground attempts summed over all clients and all three rounds. The writer and speculative workers are excluded from those counters. Shared content reuse can cut this work substantially even without a daemon. This experiment measures declarations. It cannot establish the cost of relationship extraction or justify extending durable storage.

A separate instrumented round counted extractor calls by dialect and source digest including preparation and warmup. All 270 replies matched. With six clients, cold sharing versus preparing first made 5,209 versus 431 extractor calls for 335 distinct inputs on Frontend Lab and 8,811 versus 627 for 564 on eShop. Counts include failed parses and requests with different span needs. They describe repetition, not a guarantee that every call can be replaced. Discard the earlier pilot and exclude diagnostic timing.

## Can the writer recover without blocking readers?

Compare each private prototype with the unchanged concurrent writer in a fresh six-pair series per project and width. Alternate original then prototype and the reverse, starting each series with the original. Only the writer executable varies. Readers always use the unmodified release. Keep all runs and the same resource and correctness limits. Compare prepared paths (written plus reused) and unprepared paths with the sole writer. Require 328 and six respectively on Frontend Lab and 565 and two on eShop. The split can vary when a reader warms the cache first. One final prototype run on Frontend Lab wrote 63 and reused 265. For a reliability change, require the single-writer counts and selectable registration in every prototype run, fewer failures than the original and at most 10% paired median regression for both first round and total at every width on each project.

1. **Reject fixed polling.** Retry a busy SQLite commit only after rollback, up to 16 times per group and 128 times per command with a 1 ms pause. Across 24 preparations, five groups exhausted their local budget, leaving extra gaps in four six-client runs. The first round also slowed 12.4% on Frontend Lab with six clients.
2. **Revise declaration-only retry.** Double the pause from 1 ms to a maximum of 16 ms. Stop at 32 retries per group or 512 ms of requested sleep across all groups, shortening the last pause to fit. Declaration accounting matched in all 24 runs. One eShop registration failed despite 561 writes and four reuses. The original also lost a registration in a different run. The inventory is a separate SQLite database.
3. **Test both paths in product.** Keep that declaration policy. Retry a busy inventory operation separately up to seven times (1, 2, 4, 8, 16, 16, 16 ms). Drop the previous transaction and connection before retrying inventory. Recheck checkout identity and generation before registration. Never wait inside an open transaction. Keep foreground reads and speculative work at zero wait.

All three comparisons matched all 648 replies each. In the last comparison every original writer had extra gaps. All 24 prototype runs registered and matched sole-writer counts. The declaration path retried 313 times in aggregate, at most 35 retries and 161 ms requested sleep per command. The inventory path needed no retries in that last timed series. A separate forced reader lock reproduced the inventory failure and exercised recovery. Requested sleep excludes scheduling delay and transaction execution.

| Project | Clients | First round change | Total change |
|---|---:|---:|---:|
| Frontend Lab | 3 | +2.85% | −9.35% |
| Frontend Lab | 6 | +1.54% | −6.28% |
| eShop | 3 | +2.29% | −7.31% |
| eShop | 6 | +5.31% | −12.19% |

On a separate 64-file fixture, hold a SQLite read transaction on each database in turn. Release it after observing the first retry. Both paths recovered. Sustained contention left all 64 declaration paths unprepared or the inventory unavailable, respectively. Stop the writer at a retry, reset or replace the root, then resume. Neither obsolete registration became selectable. After reset the next preparation rewrote all 64 rows. A killed writer allowed a replacement to finish. A rejected third insert still rolled back its group. These probes test registration and accounting. Earlier-generation data can still occupy disk. Fair scheduling and reclamation need separate checks.

See the [acceptance and replay checks](../../openspec/changes/index-verified-relationships/tasks.md#reader-contention-replay).

## Merged reader contention replay

**Retain bounded writer retries.** [PR #803](https://github.com/mortenbroesby/astrograph/pull/803) passed independent review and [hosted checks](https://github.com/mortenbroesby/astrograph/actions/runs/49714044521) on Linux, Apple Silicon and Intel Mac. Compare `9a242389f1070946c0515b0c2b739d24c5c90f9b` against `89911893fc748b07589be30bde61a0707bb59826`. Repeat on the integrated squash `5ae213e5a016ec8732d54a778b594dd5099f30b9` against the same base. The reviewed and merged trees matched. The locally installed candidate and rebuilt release both had SHA-256 `81fb0184d4e4151b49406c2196433933744a36e5ffaf9b76c8b688179c6145cf`.

In each series, alternate six base and new writer pairs per project and client count using the concurrent route above. All MCP readers use the base executable to isolate the writer change. Authenticate the full Frontend Lab tree against its pinned commit and eShop against its archive digest. Each series returned 648 matching answers including exact source spans, the restored-time edit, sibling and revert. Each series had 24 of 24 base preparations with extra gaps. All 24 new preparations registered the writer root as selectable and matched the single-writer prepared and unprepared totals.

Paired median changes include startup in the first round and shutdown in the total. Positive values mean slower. The reliability gate limits regression to 10% in each cell. It does not require faster search.

| Project | Clients | Candidate first | Candidate total | Merged first | Merged total |
|---|---:|---:|---:|---:|---:|
| Frontend Lab | 3 | +1.99% | −27.18% | +2.09% | −6.20% |
| Frontend Lab | 6 | −1.45% | −14.93% | −0.83% | −12.88% |
| eShop | 3 | +1.90% | −14.11% | −0.45% | −16.60% |
| eShop | 6 | +2.73% | −18.74% | −3.06% | −19.91% |

Both releases passed ten focused worktree checks and the separate held-reader probes. On macOS, observe journal activity while holding a read transaction, then release the reader after 7 ms. For the inventory probe, prepare declarations in advance so no declaration writes are needed. Both databases recovered. Disabling retries in a disposable build failed the transient inventory and declaration assertions separately. Sustained contention still produced an unavailable registration or 64 unprepared paths. Killing the writer allowed recovery. Reset or replacement prevented stale registration.

A fresh listing from the installed candidate marked a replaced root unavailable and nonselectable while its linked sibling stayed selectable. The [replacement grader](../../engineering/replay_prepared_checkout.py) rejected a changed selectable flag and treated a missing listing as unverified. Linux exercised both filename cases skipped on the local Mac. The reader timing varies between series. These results establish recovery on the sampled declaration workloads. They leave writer fairness and durable relationship publication open.

## Do two divergent agents need a longer writer wait?

**Keep immediate fallback.** On `552627f3` compare the [ordinary release](snapshot-reset.md#does-background-refill-stop-after-reset) with a private build allowing 20 ms to acquire the declaration writer after delivery, polling every 2 ms. Use two linked roots per [project](prepared-edits.md#repeat-the-comparison). Warm the original store with one declaration lookup and verify zero parses on repeat. Give each root a distinct same-size edit with restored modification time in the selected span of `slideDelta` or `GetItemsByIds`. Also test that edit plus a root-specific comment on the first 31 other paths sorted by relative name with the same extension.

For each project and edit width, run six pairs in AB BA BA AB AB BA order with a new warm-store copy per arm. Launch two fresh MCP processes together, one per worktree. Query declarations with limit five, close both and check every stored key, payload and checksum against the combined isolated reference stores. Repeat for four waves. All 384 replies matched their own worktree controls and current source spans.

Of 24 histories per arm, 17 ordinary and 12 experimental stores were incomplete after one wave. Both filled every missing key after two waves. Both parsed zero files in waves three and four. Total parses fell from 1,211 to 1,187. Paired median time changes summed through all four shutdowns ranged from −1.24% to +0.58% across the four cells. With the writer lock held externally, neither arm published anything. The private build increased delivery-to-exit time from 1.83 to 44.02 ms on Frontend Lab and 1.46 to 40.40 ms on eShop. The two-agent results do not justify adding a wait. They leave sustained fairness open. Private series SHA-256 `8ea2e9aaf7311fe7d45f63e2fc824a8757dd97f8cb5a3fc1a035b8553885c14a`.
