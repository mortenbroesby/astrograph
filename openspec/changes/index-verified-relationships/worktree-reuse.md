# What should follow a developer into another worktree?

**Recommendation for stories 1 and 2.** Share immutable syntax by content. Build each checkout's view from current paths and bytes. Collect JS/TS relationship facts during explicit preparation and keep ordinary reference requests free of speculative publication.

The [compact record experiment](../../../benchmarks/local-index/compact-relationships.md) saved 23% over ten impact queries in one process. Six cold clients still extracted identical records independently. A pinned base helped six staggered agents. For simultaneous starts, let readers proceed immediately on a miss.

## What already runs

[Each MCP client](../../../specs/architecture/README.md) starts a local process for one root. [The session](../../../src/mcp.rs) owns a [bounded warmup worker](../../../src/search.rs). After a successful flush, that worker can populate lexical or declaration records. It skips work when busy. The [CLI](../../../src/direct_cli.rs) waits for its worker before exiting. Neither is an always-on service watching the repository. Include that CLI wait in the user's elapsed time.

The [SQLite cache](../../../src/index.rs) already keys records by source bytes and analysis inputs. [Generation zero](../../../src/repository_inventory.rs) permits sharing across compatible checkouts. A reset introduces an isolated namespace for that checkout. [Preparation](../../../src/prepare_index.rs) fills declaration records and separately reports JS/TS relationship reuse, writes and gaps. The [Frontend Lab comparison](../../../comparisons/jcodemunch/frontend-lab.md) isolates the remaining relationship work. The newer [current-source investigation](../../../comparisons/jcodemunch/indexing.md) makes restored timestamps and an unchanged linked checkout required controls. The [relocation case](../../../comparisons/jcodemunch/identity.md) also rules out trusting an unchanged body as proof of owner identity. Keep the two comparator versions and tasks separate. These probes cannot satisfy the [R4 and R5 gates](../../../engineering/backlog/174.md#retrieval-roadmap) for extending shared storage.

## A worktree experiment

The product probe used the 51e6840a release build. Product source was unchanged through 7da12a20. Use the [pinned Frontend Lab tree](https://github.com/mortenbroesby/frontend-lab/tree/1f7ac856af8054cdc1fedd9a9d54637fb2415771) in two detached linked worktrees and one empty private cache outside both. Run a fresh `prepare-index --root ROOT` at each step. Change only the declaration spelling in the right checkout at gallery/demo-kit/focus.ts line 18 from focusKey to focusNow, preserving byte length and restoring nanosecond mtime.

| Action | Declarations reused | Written | Unprepared |
|---|---:|---:|---:|
| Prepare left | 0 | 328 | 6 |
| Prepare right | 328 | 0 | 6 |
| Edit right | 327 | 1 | 6 |
| Check left | 328 | 0 | 6 |
| Restore right | 328 | 0 | 6 |
| Reset right and prepare again | 0 | 328 | 6 |
| Check left again | 328 | 0 | 6 |

Before restoring, declaration search for focusNow returned the changed location only on the right. Coverage remained partial. This one history demonstrates declaration reuse. It does not establish full membership, worktree startup speed or relationship correctness.

## What repeats after preparation?

**Keep the second source read.** On [445ff68f](https://github.com/mortenbroesby/astrograph/tree/445ff68f2b99a8ac2b435619d23e2df6b07d9d7f), the first prepared focusKey request skipped 323 file analyses and reused 298 import span records. It still read 333 files twice. The final pass checks whether the evidence is current. The first preparation handed 327 checked trees to relationship capture. B reused all 327 facts. Parser calls across A, B, the edited B and the reverted B were 334, 6, 7 and 6.

Use the [five Frontend Lab questions](../../../comparisons/jcodemunch/frontend-lab.md) at 1f7ac856. Freeze the 30-second operation and 512 MiB process ceilings and keep existing extraction and storage bounds. In a separate release build, subtract nested timer intervals on each thread. Across the first ten prepared requests, median exclusive time per request was 56.3 ms for reads including revalidation, 10.8 for scan and binding proof, 10.3 for parsing, 5.1 for discovery, 2.3 for imports, 1.4 for hashing, 0.6 for syntax collection and 0.2 for reporting. Cold A spent 19 ms on record lookup and decoding and 99 ms on batch and snapshot writes. Worker and foreground times overlap.

**Two-client crossover.** In three alternating pairs, compare the ordinary release with caching disabled against one preparation followed by the same concurrent requests. Ask the five questions, retarget B's focus.test.ts import without changing its size or timestamp, ask focusKey, restart B after reverting and ask again. Include process exits. Preparation paid back on the first paired question in all three trials. Median first pair fell from 1.289 to 0.968 seconds and total from 8.239 to 1.666 seconds. The prepared home occupied 598,016 bytes. These diagnostic trials supplement the [six-pair publication comparison](../../../comparisons/worktree-indexing.md#when-to-publish).

**Isolation.** The seven declaration counts above repeated exactly. In a separate 14-round journey, disabled, prepared and instrumented clients matched all 28 replies per arm. Add identical untracked imports with different local owners, commit, switch away and back, delete, restore, reset B and restart it. Only B gained the extra use at bytes [72, 80). Across 1.2 idle seconds per arm, neither client's CPU time changed at 10 ms resolution and allocated storage stayed flat.

**Dialect boundaries.** Use identical named imports across JS, JSX, MJS, CJS, TS, TSX, MTS and CTS, plus an alias through a barrel. Retarget the barrel in B with the timestamp restored. B returned nine, eight and nine sites through edit and revert. A kept nine. Both the malformed and eval inputs stayed visibly skipped. All 72 reference, declaration and lexical replies matched across live, prepared, unavailable-key and instrumented runs, including multibyte CRLF spans. With and without relationship storage, the release produced identical declaration and lexical row hashes covering keys, payloads and checksums.

## How much work might be avoidable?

A separate local Rust 1.90 release probe used Astrograph's Tree-sitter grammar versions, BLAKE3 and SQLite on an Intel i5-7360U Mac. It did **not** implement Astrograph queries. The prediction was that reading current bytes and reusing a simple list of occurrences could beat re-extraction across the whole tree.

- Verify all 566 exported blobs. Freeze a sorted roster of all 336 JS, JSX, MJS, CJS, TS, TSX, MTS and CTS files (770,100 bytes), including hidden files. This suffix roster differs from product discovery.
- Read every file on every pass. Key the isolated scratch table by hashing extension, a zero byte and contents. For each file store a parse-error flag plus preorder tuples of node kind (u16), start and end bytes (u32 each) for identifiers, import and export statements, calls, function declarations and expressions, arrows, variable declarators and assignments. Use one transaction, check span bounds and hash the ordered keys and payloads. Treat the six error flags as uncertainty.
- Repeat three times with a fresh database each time. Run parse-only, live extraction, cold fill, a new process reading the same files, then another after replacing focus with focuz in the package specifier in demos/canvas-tv/remote-pad.tsx with size and mtime restored. Recompute the edit live. In the middle trial run live extraction after the unchanged read. Stop on any digest mismatch or unexpected miss. Time inside each process after reading the roster through database close. OS cache state was uncontrolled.

| Stage | Median ms | Files parsed |
|---|---:|---:|
| Parse only | 177.49 | 336 |
| Parse and extract | 219.45 | 336 |
| Extract and persist | 243.04 | 336 |
| Unchanged read | 14.29 | 0 |
| One edited import | 13.68 | 1 |

All paired digests matched. The payloads used 359,616 bytes and the database 483,328 bytes. Repeating the prototype on the linked worktrees gave 336, 0, 1, 0 and 0 misses through the restore step. This prototype excluded discovery, trust checks, binding, resolution, reporting and session overhead. It did not measure a daemon, an end-to-end speedup or the cost of adding extraction to an existing parse.

**Counterexample.** Removing just the tuple for navigation.ts bytes [1230, 1260) in the scratch database passed bounds checks with zero cache misses and changed the result digest. The probe lacked production integrity checks. A content key proves which input was requested. A candidate list also needs completeness protection. Preserve the [forged omission test](tasks.md) even when a checksum passes.

## Proposed experiment

1. **Share the object.** Store one immutable, bounded record per compatible source digest, dialect, grammar and extractor version in the existing generation scope. Represent names and owners by file-relative spans. Keep unknown syntax explicit. Use a typed record family rather than assuming every item in a flush has the first item's type. Never persist an absolute path, resolved package, final caller edge or session handle inside the object.
2. **Rebuild the view.** For every request derive the eligible path-to-object map from current membership and live bytes. Instantiate reverse lookups in memory for that root. Equal files at two paths can resolve the same relative import to different providers. Test moves, untracked and ignored files, deletions, changed manifests and identical content at two paths. A Git tree can suggest a starting roster. HEAD, index status, mtime and watcher silence cannot prove current bytes. Avoid storing a second history graph until mapping or assembly dominates measured cost.
3. **Capture once while parsing.** On an explicit cold preparation trial, derive declarations and relationship facts from the same parse where supported. On an existing declaration hit, fill only a missing relationship record. For interactive use, compare collecting compact spans during an already required parse against deferring extraction to a bounded worker. Measure added first-response latency and lost work when a worker is busy. Drop speculative work before delaying a foreground request. Keep independent memory, byte and time limits. Explicit preparation must account for dropped records.
4. **Warm across worktrees.** A first checkout can seed the common records. A new one reads and hashes its own files and computes only misses. Treat a detached commit, dirty edits and a revert as ordinary inputs. Coalesce duplicate work within a batch. Across processes, compare coordinated publication with the serialized control below. Publish only to the captured generation, recheck reset and discard obsolete work. Never use an incomplete or untrusted row as proof of absence.
5. **Test a daemon only if needed.** Compare live, explicit preparation and opportunistic capture first. If multiple clients repeatedly parse the same misses or queue delays still dominate, simulate a single shared work queue on those traces. Only then consider an opt-in per-user service with local permissions, cancellation, bounded disk and memory, crash recovery, version negotiation and an off switch. Watch events can prioritize work. Foreground correctness must survive dropped events, service failure and no Git metadata. Require independent benchmark and owner review before introducing a process boundary.

Measure setup, idle CPU, concurrent cold starts, warm restarts, first response, end-to-end time including shutdown, database growth and avoided parses at identical evidence. Report the first query count where cumulative cost improves. Retain the simpler path if the advantage disappears after charging setup or if a stale, missing or cross-checkout answer passes.

## Three or more agents

**Finding.** Retrieval isolation and preparation reliability are different questions. On the same build and fixture, start three processes, one per linked checkout, or six, two per checkout. Use a barrier before each concurrent round and fresh external cache directories for independent histories. These exploratory controls tested declarations. The [publication replay](#publication-replay) below also checks relationships.

| Control | Observation |
|---|---|
| Three simultaneous cold preparations, three histories | One of nine returned unavailable. The other eight reported 155–222 unprepared files each, versus six with one writer. |
| Six simultaneous cold preparations, one history | All six were partial with 263–287 unprepared each. |
| Seed once, then prepare concurrently at three and six | All nine reused 328 and wrote zero. One inventory update was unavailable. |
| Serialize explicit preparations externally at three and six | In each trial one writer wrote 328, all followers reused 328 and all registrations succeeded. Last completion took 1.09 s and 1.38 s respectively. |
| Interrupt one cold writer and prepare sequentially | After killing the private writer about 120 ms after database creation, a sibling reused 24 records and wrote 304. Subsequent preparations reused 328. |

Use the same cache only within a history. For the serialization control take one blocking advisory file lock outside the checkouts around each whole command. This isolates overlapping preparations as a variable. It is a benchmark control, not a proposed global foreground lock. The counts are per response. They do not measure unique missing rows or duplicate parses. The [store](../../../src/index.rs) sets zero busy timeouts. The observations are consistent with contention but do not identify each failure's cause.

In separate persistent MCP histories start from an empty cache or the seeded state after concurrent preparation. At each concurrency level search for the expected declaration and the absent alternative in each session at baseline, after the restored-time edit in the second checkout and after restoration. All 108 calls passed the expected hit or empty check. Positive answers matched path, line and exact excerpt against local bytes. A preliminary harness expected CLI-shaped replies and was excluded before rerunning with the public MCP array. The clients changed state between rounds. This does not test a concurrent mutation inside a query or establish relationship isolation.

### Coordination to test before a daemon

- Keep handles, membership, configuration, selected roots and coverage private to the requesting process. Share only compatible immutable facts. Assign durable writes to a short-lived participant in the existing cache scope. Use a process-owned lock or equivalent crash-released primitive. Start with one cooperating publisher per store. Test fairness across unrelated repositories before splitting ownership.
- On a miss, coalesce duplicate keys in a bounded batch. After winning publication rights, recheck which content is still missing. Parse outside SQLite transactions. Use short idempotent commits. Release between bounded batches. Never hold a transaction while waiting for another process or a client.
- Interactive readers use validated records or live analysis immediately. Speculative work yields to foreground work and may be dropped. Explicit preparation waits within its own limit, rechecks committed rows and reports the reason for remaining gaps. Every checkout validates its own membership and registers its own outcome, even when another checkout supplied all facts.
- On exit, reset, interrupted write or a busy store, recover from committed rows only. A replacement must recheck the requested generation before publication. Test that agent B can recover when A dies, while C continues to read the right current bytes. Charge retries, discarded work and peak queue size. If this fails under load, compare a persistent coordinator against the same tests.

### Publication replay

On `2819429c`, three or six clients shared three linked Frontend Lab roots at `1f7ac856`. Compare simultaneous cold starts, a single seed followed by concurrent starts, external serialization and isolated caches. All 16 release and instrumented runs registered every client in one wave. Simultaneous preparation matched serialization at 346 and 364 declaration parses (328 once plus six unprepared files per client), versus 1,002 and 2,004 isolated. Across empty and seeded histories, 324 concurrent MCP replies matched current declarations, absent alternatives and reference sites through a same-size, restored-time rename and revert. Ten preparations deferred the edited fact. Keeping the edit until the last reader exited required one write, then all clients reused 327 facts.

Stop a writer after 16 rows, then kill it or reset its registered checkout before resuming. Readers matched uncached answers during the pause and after recovery. Reset canceled publication and preserved the existing snapshot in both runs. Retain the process lock and live fallback. In 12 consecutive preparations per client nobody missed registration, though the slowest six-client command took 2.779 s versus 0.716 s serialized. In three paired histories with two agents, all 216 preparations completed, including an unrelated editing checkout whose worst wait including preparation was 626 ms versus 184 ms serialized. This gives no fairness guarantee under sustained arrivals. Keep the [daemon decision](../../../benchmarks/local-index/coordination.md) separate.

Reject the [inherited reverse lookup](tasks.md) on size and measured benefit. The private candidate matched live answers through owner swaps, configuration-only changes, branch changes and removal of the parent. Reset after the first 16 declaration writes canceled publication and preserved the original snapshot. With both slots pinned, replacement deferred. Releasing one pin allowed eviction while the other checkout still reused all eight facts. Keep compact import spans and resolve against each checkout.
