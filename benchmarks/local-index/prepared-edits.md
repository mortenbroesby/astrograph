# Should a prepared session refresh after every save?

**Keep the prepared session open.** On these two declaration lookups, a second explicit preparation after the edit made the first answer slower in all twelve pairs. It never paid back within eight further requests. Starting from scratch, live lookup was fastest for a single edit and answer. Preparing once paid back for repeated queries.

For the [merged grouped writer](#when-does-preparation-pay-off-after-batching), the first sustained saving came at one additional lookup on Frontend Lab and two on eShop. The original measurements below describe the earlier writer.

## Evidence

Medians in milliseconds on the integrated [#788 release](https://github.com/mortenbroesby/astrograph/commit/a99216793099e31894af592a78bd029a0e4f5b3f). Each row has six trials per route. The first column of times starts at the save, including any refresh. The next three include startup, any initial preparation, original lookup and all requests through the indicated edited answer. The last also includes shutdown.

| Project and route | Since save, first | Total, first | +4 queries | +8 queries | With exit |
|---|---:|---:|---:|---:|---:|
| Frontend Lab live | 260 | 578 | 1,640 | 2,691 | 2,693 |
| Prepare again | 165 | 1,186 | 1,396 | 1,603 | 1,605 |
| Prepare once | 52 | 1,091 | 1,296 | 1,501 | 1,502 |
| eShop live | 336 | 730 | 2,069 | 3,438 | 3,442 |
| Prepare again | 255 | 1,715 | 2,083 | 2,446 | 2,451 |
| Prepare once | 101 | 1,568 | 1,936 | 2,304 | 2,309 |

The first sampled sustained benefit for preparing once versus live was **four additional questions on Frontend Lab and eight on eShop**. On eShop the four-query saving was only 6.5% paired. These are intervals between sampled checkpoints, not exact crossover counts. Require paired median savings of at least 15% and 20 ms, with five of six wins at that checkpoint and every later one including exit. Preparing again must beat both other routes with setup included. It beat live at the same sampled checkpoints but never beat continuing the session.

All 396 timed lookups returned the labelled bytes, including 36 sibling checks. Coverage was always partial. The declaration store left six files unprepared on Frontend Lab and two on eShop. Each active session made one original and nine edited calls. Requests and replies were 161 and 867 bytes on Frontend Lab, 164 and 1,488 on eShop. Initialization added 237 sent and 153 received. Each preparation returned 112 bytes. No client retries or timeouts. Largest observed process RSS was below 26 MiB and the largest final store below 0.5 MiB. No compiler or SCIP preparation is included.

## What repeated?

All 66 responses in a separate instrumented round matched the release's full lookup results. Counts below include the foreground lookup and any explicit refresh through the first correct edited answer. The content keys count declaration source digests. Source bytes include the final hit reread.

| Project and route | Source bytes | Content keys | Registered parser calls |
|---|---:|---:|---:|
| Frontend Lab live | 773,509 | 0 | 334 |
| Prepare again | 1,545,963 | 668 | 1 |
| Prepare once | 773,509 | 334 | 1 |
| eShop live | 1,012,733 | 0 | 567 |
| Prepare again | 2,004,614 | 1,134 | 1 |
| Prepare once | 1,012,733 | 567 | 1 |

Without another preparation, the initial edited request hit 333 or 566 records. Background publication added one digest per project after the response. No explicit writer lock sleeps were observed. Instrument successful source reads in `search::read_source`, declaration keys in `index::Index::declaration_key`, parser calls in `declarations/registered.rs` and lock retries in `index::declaration_writer`. Separate request number and warmup thread. Match unchanged inputs by content hash. Time the unmodified binary only.

**Decision for [R4 and R5](../../engineering/backlog/174.md#retrieval-roadmap).** Existing declaration reuse removes most parses. Refreshing after each save duplicates reads and hashing. Keep current validation and skip an automatic full refresh. This comparison does not isolate a material cost for any single remaining step. Leave shared storage expansion gated. Relationship extraction, binding, a held-out checkout and a daemon require separate trials.

## Repeat the comparison

Use Rust 1.90.0, `cargo build --release --locked` on Intel macOS 13.7.8, Python 3.14.4. Release SHA-256 `c2b3a6dfecf5f6e615c103bc27cde30c18fc2305d54bfc65afa9551f99077098`. Keep source and raw responses private.

- Verify the full [Frontend Lab export](../frontend-lab/README.md) at `1f7ac856af8054cdc1fedd9a9d54637fb2415771`. In `gallery/demo-kit/focus.ts`, change the positive step in slideDelta from 1 to 2. Require lines 25–29 and bytes [865,1054).
- Extract the MIT [eShop archive](https://github.com/dotnet/eShop/tree/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd) with SHA-256 `e3d00773c86380bfcaf5175f171f82e4538a7603f2cc44402f1529ef98e53d54`. Rename the local items to found at definition and use in CatalogApi.GetItemsByIds in `src/Catalog.API/Apis/CatalogApi.cs`. Require lines 207–214 and bytes [9577,10027), including the attribute. An excluded instrumentation pilot caught the omitted attribute. Retain the independent method-only check at [9681,10027) too.
- Commit each full tree and add a detached sibling. Start each route from original bytes with a fresh private home and store. L disables caching, P prepares before startup and after saving, S prepares only before startup. Use all six orders LPS, PSL, SLP, SPL, PLS, LSP, alternating project order starting with Frontend Lab. Run sequentially. OS page cache is uncontrolled.
- Initialize one stdio MCP session per route and request `search_code` in declarations mode by exact name with limit five. Preserve file size and restore nanosecond mtime on save. Check the original, first edited answer and 1, 2, 4 and 8 additional identical queries. Check every intervening reply too. Then open the untouched sibling with the same cache. Require one hit with the labelled path, lines, byte range and live excerpt. Reject the old excerpt at all 324 edited positions. Require equal results across routes including coverage.
- Sum elapsed operation times, excluding fixture writes, grading and the separate sibling check. Reject operations over 30 seconds, peak process RSS over 1 GiB or a final store over 1 GiB. Store size was checked after shutdown, so peak disk usage is unknown. Repeated identical lookups favor reuse. Reopen this decision if a different edit mix or measured relationship workload reverses the margin.

## What still costs time?

**Test bounded writes in explicit preparation.** A private prototype cut the total time for preparing and answering ten questions by about 30% on both projects. Nearly all the gain came before the first question. This leaves [R5](../../engineering/backlog/174.md#retrieval-roadmap) open. No experiment here measures reuse of durable relationship facts.

At `c2e22c8f894bd515b5bc60d8344b30f883adb9af` use the same two exports, labels and prepare-once route above. Locked Rust 1.90 release on Intel macOS 13.7.8. Each run has an empty private cache, an original query, a same-size edit with restored modification time, nine edited queries, then a separate original query in a linked sibling. Charge preparation, MCP initialization, ten active queries and exit. Exclude fixture setup, grading, the edit and sibling control. File system caches were uncontrolled. Compare within each block, alternating project order. Require identical raw replies against the unmodified release and independently check paths, lines, byte spans, excerpt hashes and C# owner. Keep partial coverage visible.

### Warm declaration search

Two diagnostic pairs per project matched on all 88 replies. Median milliseconds across the last eight calls of each instrumented run follow. Medians need not sum. SQLite includes checksum and decoding.

| Project | Discovery | Path and metadata | Read and UTF-8 | Key | SQLite | Other | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Frontend Lab | 4.66 | 21.08 | 9.63 | 0.95 | 13.34 | 1.64 | 52.33 |
| eShop | 13.90 | 40.08 | 16.20 | 1.27 | 18.75 | 2.18 | 92.40 |

Warm requests still read 335 and 568 inputs including the excerpt, with 334 and 567 cache hits. To isolate causes, time a separate release without instrumentation. O uses original behavior, Q caches the SQLite statement per connection, F tests macOS no-symlink opens with descriptor path checks and canonical fallback, X combines Q and F. Run OQFX, XFQO, QXOF, FOXQ, FQXO, OXQF. All 528 replies matched.

| Project | O total ms | Q saving | F saving | X saving |
|---|---:|---:|---:|---:|
| Frontend Lab | 1,503 | 4.26% | 14.14% | 16.25% |
| eShop | 2,333 | 5.68% | 18.33% | 21.31% |

Neither isolated change reached the 15% paired total threshold on both projects. The combination was exploratory. Keep existing portable path checks. Faster file validation provides no evidence that storing more facts pays off.

### Bounded preparation writes

Compare O (unmodified autocommit), U (one explicit transaction per record) and B (up to 16 distinct records per transaction). Run OUB, UBO, BOU, BUO, OBU, UOB. B flushes before exceeding 512 KiB of serialized payload and handles a larger record alone. Parse, serialize and checksum outside the transaction. Count duplicates as reuse only after commit. Keep the existing writer lock and generation. No changes to search writes, schema or durability settings.

| Project | Setup O / U / B ms | Total O / U / B ms | Paired B saving | Last eight O / B ms |
|---|---:|---:|---:|---:|
| Frontend Lab | 921 / 919 / 478 | 1,505 / 1,515 / 1,056 | 449 ms (29.91%) | 415 / 411 |
| eShop | 1,265 / 1,322 / 594 | 2,275 / 2,309 / 1,584 | 686 ms (30.25%) | 731 / 730 |

B won six of six blocks per project. U lost 0.27% and 2.16% on paired medians. O to B median CPU seconds fell from 1.33 to 1.03 and 2.13 to 1.64. Median paired peak RSS changed by −0.23% and +0.99%. Median final store sizes were 484 to 484 KiB and 324 to 332 KiB. All 396 replies and preparation results matched, including six and two unprepared inputs. Release SHA-256 prefixes were `f84af61778b4` (O) and `fcca4644f842` (U and B).

The three and six client worktree regression passed. With a reader blocking commit, all 19 inputs including one duplicate stayed unprepared. Retry wrote 18 and reused one. After expanding to 501 paths and killing the writer with 34 distinct rows committed, restart wrote 466 and reused 35. SQLite integrity passed. This checks restart between groups. Require an independent rollback check within a group before shipping. A busy database can lose a whole group of cache writes, so test partial reporting and live fallback explicitly.

Use the [candidate and merged replay checklist](../../openspec/changes/index-verified-relationships/tasks.md#batch-preparation-replay) before retaining this optimization.

## Merged preparation replay

**Retain grouped publication for explicit declaration preparation.** [PR #800](https://github.com/mortenbroesby/astrograph/pull/800) preserved the extractor fingerprint. A first draft changed it and rewrote 19 unchanged inputs. On the final release, preparing those inputs with the base, candidate and base again produced 19 writes, then 19 reuses on both transitions.

Compare locked releases from `fb5e1d77138d5c4b851bc0fe33f30ca827835c80` and independently verified `2773b08d76ea627305620414d763f1f7801a887f`. Repeat against the same base after integration at `cdd1f8fab8ec7d76840929f57f7ee15e93f39fe0`. The reviewed and merged trees matched. The rebuilt binary matched SHA-256 `4555afe8c425d3f019a6550cea244698515f3ac6984072b40140b17308874449`. Each series used six alternating pairs per project, starting with the base, and the same prepare-once route and checks above. Each matched all 264 raw replies and the independent source labels. Every pair favored batching for total time.

| Series | Project | Setup ms, base → new | Total ms, base → new | Paired total saving | Paired peak RSS change |
|---|---|---:|---:|---:|---:|
| Candidate | Frontend Lab | 903 → 487 | 1,481 → 1,064 | 27.9% | +0.5% |
| Candidate | eShop | 1,314 → 595 | 2,315 → 1,582 | 31.6% | −0.5% |
| Merged | Frontend Lab | 922 → 486 | 1,498 → 1,067 | 28.7% | +0.4% |
| Merged | eShop | 1,322 → 623 | 2,318 → 1,609 | 30.9% | +1.4% |

The merged paired median savings were 428 and 710 ms. Median CPU seconds fell from 1.32 to 1.03 and 2.15 to 1.66. Median final store sizes stayed at 484 and 324 KiB respectively. The last eight queries were 1.1% slower on Frontend Lab and 1.3% faster on eShop. This does not establish a warm-query benefit. The separate live comparison below measures the new crossover.

Separate three and six client checks on the full projects used three linked roots. Both releases registered all roots and wrote each unique row once per group. Frontend Lab wrote 328 and left six inputs unprepared. eShop wrote 561, covering 565 inputs with duplicates, and left two unprepared. Scheduling order varied. This checked concurrency correctness without timing it.

[Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/49703070276) passed on Linux and both Mac architectures. Linux exercised both filename cases skipped locally. Forcing a second insert failure preserved the earlier committed group and rolled back the failed group. Removing the transaction exposed two rows instead of one. The merged release passed eight preparation and recovery regressions. With a reader blocking commit, all 19 inputs stayed unprepared and live lookup returned the correct excerpt. Restart after killing the writer recovered all 501 paths. Fairness, reset races and durable relationship publication remain open.

### When does preparation pay off after batching?

Repeat the original three-route protocol on the merged #800 binary, including all six orders, original lookup, restored-time edit, sibling and exit. All 396 replies matched the original release byte for byte. Median cumulative milliseconds include preparation and startup. Follow-ups are identical lookups after the first edited answer.

| Project and route | First edited answer | +1 | +2 | +4 | +8 | With exit |
|---|---:|---:|---:|---:|---:|---:|
| Frontend Lab live | 576 | 832 | 1,102 | 1,637 | 2,666 | 2,667 |
| Prepare again | 756 | 805 | 860 | 965 | 1,167 | 1,169 |
| Prepare once | 648 | 699 | 753 | 857 | 1,064 | 1,065 |
| eShop live | 723 | 1,056 | 1,393 | 2,082 | 3,415 | 3,419 |
| Prepare again | 1,013 | 1,107 | 1,195 | 1,373 | 1,740 | 1,744 |
| Prepare once | 849 | 942 | 1,034 | 1,214 | 1,581 | 1,584 |

Preparing once first cleared the sustained margin over live at **one follow-up on Frontend Lab** (16.4%, six wins) and **two on eShop** (25.8%, six wins). The first eShop follow-up saved 11.5%, below the 15% threshold. Live lookup still had the lowest median through the first edited answer. Preparing again lost to continuing at every sampled checkpoint in all twelve pairs. These thresholds apply to the two repeated declaration queries only.
