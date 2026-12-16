# Can long-lived agents keep reading during cleanup?

**Keep the single pass at close as the conservative control.** In private declaration trials, a small memory cache let all six agents reuse records while cleanup ran. That result depended on the workload. Starting empty, preparing the project and editing a file gave a much smaller benefit.

## Challenge the gate

Use the [automatic pressure fixture](automatic-pressure.md) at `cc42203a` with 3,574 records and the same page thresholds, cursor and batch limits. Keep locks in fixed files. Stage each new reader frame separately and atomically rename it over the previous state. One process owns each slot. Only cooperative binaries, precreated private files and a fixed store per process participate. This tests neither hostile storage nor power loss.

Start six MCP processes and warm the original, edited and reset view on both projects. Hold a shared gate across warmup to suppress early cleaning. Release it and run 18 rounds without closing a client. Compare three schedules.

- **Continuous.** Dispatch the next six requests as soon as the last answer arrives.
- **Skew.** Dispatch five together. Send the sixth 202 ms after the five finish, near the [200 ms idle trigger](https://github.com/mortenbroesby/astrograph/pull/807).
- **Gaps.** Pause 400 ms after each round.

Verify every raw reply including coverage against the pinned controls and reopen each returned span. Check all active payloads and checksums before closing. Count observed paths parsed separately from reply correctness. Require no warm parses, progress during continuous and skewed traffic, occupancy under 720 pages after the gapped rounds and at most 10% median round regression against cleanup at close. Allow one bounded attempt per trigger.

When the gate is busy, signal a pending reader and check again at the first key after file discovery. The cleaner checks for pending readers on entry and before commit. Neither waits for the other. In forced controls on both projects, holding the gate through discovery caused live parsing with an exact answer. Releasing it after the signal allowed complete reuse. On skewed traffic the retry reduced the idle trigger's searches with parsing from 18 of 108 to zero. Continuous requests provided no idle window.

| After each response, continuous traffic | Searches parsing again out of 108 | Records removed |
| --- | ---: | ---: |
| Signal and retry | 29 | 64 |
| Allow reads of previously protected keys during contention | 9 | 1,024 |
| Same with a write-ahead log | 2 | 708 |
| Retain verified values in the reader | 0 | 1,028 |

The middle two variants consult the process's published filter and still require an exact key lookup and a valid checksum. Filter membership cannot authorize an answer. The write-ahead trial sampled up to 160,520 bytes of SQLite sidecars at round boundaries. This excludes transient peaks. None of the first three alternatives passed the warm-search requirement.

## Repeat the memory variant

Keep up to 1,024 verified serialized declaration values and 512 KiB of payload per reader process. Admit only after a successful SQLite read, checksum and decode. Use the complete key from the current source, dialect, extractor and generation. Keep membership, paths and coverage live. On a memory hit, decode the bytes again. On a miss without the gate, parse live. Test with rollback journaling and one maintenance attempt after flushing a response. Discard an initial run that launched the previous variant. Check the executable digest before the replacement series.

Repeat three times, alternating order with the same probe using close-only cleanup and no memory cache. Measure the slowest individual request in each round, excluding deliberate gaps. Report the median of the three run medians and the records removed before exit. These timings combine scheduling and memory reuse.

| Six clients | Close only, ms | Memory and cleanup, ms | Records removed per run |
| --- | ---: | ---: | --- |
| Continuous | 234.8 | 190.1 | 797 / 432 / 931 |
| Skew | 188.7 | 150.9 | 1,024 / 1,024 / 1,024 |
| Gaps | 237.4 | 193.0 | 1,024 / 1,024 / 1,024 |

Close-only removed nothing before exit. The memory variant also removed 1,024 records each time with three skewed clients on Frontend Lab original, Frontend Lab reset and edited eShop. All 1,134 measured requests in the memory repeats avoided parsing. Continuous traffic reached 646, 703 and 616 occupied pages. Progress varied even with identical inputs.

In separate controls, hold the gate over a same-length restored-time edit and revert. Only the changed path parsed. Both original siblings stayed exact. After two resets a busy gate forced 165 Frontend Lab and 567 eShop paths to parse even after warming the new generation. Old keys occupied the bounded memory table.

## Charge preparation and the first edit

Apply the [ten-query preparation and edit protocol](prepared-edits.md#warm-declaration-search) on fresh stores with six alternating pairs per project. Charge tracking setup, preparation, MCP initialization, the original lookup, nine edited lookups and exit. Check the original sibling separately. Compare the unmodified release with the memory variant and cleanup after responses. Require six-pair median savings of at least 15% and 20 ms, at least five wins and no more than 25% median peak RSS growth on both projects.

The first series saved 5.1% on Frontend Lab and cost 3.3% on eShop. It attempted maintenance even when the entire file was smaller than the pressure threshold. In a second variant skip maintenance when the declaration file cannot contain 720 pages and clear the memory table on generation change. Repeat the two-reset control. Both projects parsed all paths immediately after each reset and zero with the gate held after warming each new generation.

| Second series | Median total ms, release → probe | Paired total saving | Last eight saving | Median first response ms, release → probe |
| --- | ---: | ---: | ---: | ---: |
| Frontend Lab | 1,073 → 958 | 11.3% | 27.1% | 104 → 108 |
| eShop | 1,586 → 1,435 | 9.7% | 20.3% | 148 → 152 |

The second variant won all six pairs on both projects. Paired median peak RSS changes were −1.1% and +0.6% respectively. Both series matched all 264 raw controls each, including partial coverage. Neither qualified on total time. The later requests alone would have given the wrong decision. The second series did not repeat the concurrent pressure matrix.

**Decision.** Keep generation-scoped memory reuse as a lead for reader isolation. Do not expand shared storage on this evidence. The test did not isolate the cost of durable relationship extraction or verify a production cleanup policy. Saturation within a generation, hostile or replaced storage, diagnostic delivery, physical recovery and cross-store limits remain open. The next comparison needs to measure relationship work directly on both projects before using the held-out checkout.

## What happens when every reader slot is busy?

**Keep individual reader protection for further trials.** A process-wide shared lock made extra readers fast but stopped unrelated cleanup. Growing the slot pool on demand let cleanup proceed. It still left a reader beyond the limit unprotected and missed a shutdown bound. Neither prototype qualifies for production.

At `3ac63f56` use the [single pass on close](automatic-pressure.md) with a prefilled disposable declaration store, 3,574 records and 792 occupied pages. The eight slots belong to eight separate MCP processes querying the same original Frontend Lab view. Then start three or six extra processes at a barrier. Three use the third Frontend Lab view and the original and third eShop views. Six use all six views. Each asks twice and exits. Check raw replies against frozen controls and reopen the labeled excerpt in its own root. Check the retained payloads and checksums separately.

Two private releases each compare A (eight slots, live fallback when full) with B under the same binary. Use six blocks AB BA BA AB AB BA with alternating group sizes, fresh stores and private homes. Charge first launch through last exit of the extra group, excluding the existing readers' setup and shutdown. Include validation, additional slot creation and any maintenance by the group. Require no lost active records, no warm reparsing and at least 15% and 20 ms median paired savings with five wins in six per size. These results apply to the artificial saturation case only.

| B policy | Extra clients | Median group ms A → B | Paired savings | Wins | Rows removed by B across six bursts |
|---|---:|---:|---:|---:|---:|
| Shared lock | 3 | 1,105 → 402 | 63.67% | 6 | 0 |
| Shared lock | 6 | 2,008 → 658 | 66.90% | 6 | 0 |
| Individual slots | 3 | 1,067 → 364 | 65.47% | 6 | 384 |
| Individual slots | 6 | 1,937 → 645 | 66.69% | 6 | 384 |

Each B reused all 108 additional queries. Each A reparsed 50,052 files across those queries despite a warm store. All answers matched. The test drivers checked raw equality in memory and saved timing and parse logs.

### Does a quiet reader block cleanup?

- **Shared lock** (`dbf5cf25b77e`). When full, keep a shared gate and a private 4 KiB Bloom filter until the next successful slot acquisition or process exit. After the eight readers left, three maintenance attempts still made no progress while a ninth reader was idle. A new request transferred its filter to a free slot, after which cleanup reached the lower target without losing that reader's records. Killing it also released the lock. A normal exit without a slot lost the recency information. Same-day pressure then removed 110 required Frontend Lab keys or 155 eShop keys in separate trials.
- **Individual slots** (`22a8f2ba9141`). Create lock and state files on demand up to 16 pairs under the shared gate. Start from zero pairs. After eight readers leave, suspend two additional readers on the third views with SIGSTOP. On fake day 32, 17 ordinary closes removed 1,088 rows and reached 588 occupied pages. Both resumed warm. In a separate same-day history both views survived normal closure. After abrupt termination and aging to day 32, 110 and 155 keys were reclaimable. A truncated first state file caused live fallback and deferred deletion. The harness restored it before retesting.

### What does the seventeenth reader lose?

With all six views already represented among 16 owners, a seventeenth eShop client parsed 567 paths twice. Once a slot opened, it reused all 567. The 16 one-day state files totaled 131,728 logical bytes.

Challenge that result with 16 owners on just the original Frontend Lab root. The seventeenth reader alone needs the third eShop view. It answers live and remains open. Free one slot and apply pressure before its next request. Even on day one, 155 required keys were gone. It had to parse 156 paths and reused 411. A separate admitted ninth reader on that view could close and return fully warm under pressure on day one or two. On day 32 it also parsed 156 paths. Keys and paths count different things. A live answer after refused admission carries no promise of cache protection.

### How long does closing take?

With six clients and no preexisting readers, repeat six pairs using the individual-slot binary. All 144 queries reused warm data. Median paired group time increased 0.20%, within 10%. The maximum observed close increased from 20.62 to **36.32 ms**, missing the 30 ms limit. The slowest process logged only 0.23 ms in its unsuccessful maintenance attempt. Close includes closing stdin, waiting for exit and reading stderr.

In a separate six-pair diagnostic, observe the same processes with both Python's timed wait and macOS kqueue exit notifications. Seven of 72 timed waits including stderr ran more than 5 ms past the observed exit. The two closes over 30 ms measured 44.13 and 31.08 ms, with exit notifications at 25.39 and 11.53 ms respectively. Thread scheduling affects both observations. This cannot explain the earlier outlier conclusively or change its result. Separate exit and client-observed latency in future trials.

These are cooperative clients using one trusted private directory per history. Sixteen is an experimental ceiling. Occupied pages exclude free pages and side files. Safe replacement, recovery of damaged metadata, total physical limits and visible deferral remain open.

## Can extra readers share protection?

**Reserve an update before admitting a reader.** When every private slot is in use, a shared record can protect additional readers. A single lifetime lock for the entire group keeps unrelated keys alive. Even with separate locks, more readers than update files can produce the same problem on a smaller scale. Keep automatic cleanup experimental.

### Saturation protocol

Repeat the [reader saturation trial](#what-happens-when-every-reader-slot-is-busy) at `3529a365` with **16** existing owners on the original Frontend Lab view. Each private release toggles between live fallback at capacity and its own alternative. Start three or six extra clients at a barrier. Keep the same roots, two lookups per client, six paired blocks, payload checks and resource limits. Charge extra client startup through last exit. Repeat the six-client control without prior owners. A maximum 30 ms observed close applies to the ordinary control. Report the saturated tail separately.

The prototypes combine 4 KiB Bloom filters by setting every bit present in either input. A lock records whether a group still has live readers. Dated filters retain recent demand separately. All experiments use a trusted temporary directory, one cache location per process and prefilled declarations. The six-file limit below is a test parameter.

| Prototype and release SHA-256 prefix | Three extra | Six extra | Ordinary six, paired change in elapsed time | Ordinary maximum close |
|---|---:|---:|---:|---:|
| Merge after lookup `05e110144292` | 64.88% | 68.04% | +0.15% | 20.76 ms |
| Reserve before lookup `73003b3283e4` | 63.62% | 69.10% | −2.42% | 18.57 ms |
| Separate lifetime locks `61268f46b433` | 64.84% | 67.87% | +0.23% | 17.59 ms |
| Rewrite on first use `f5a456262e70` | 65.30% | 67.25% | +1.20% | 10.82 ms |

The extra-client columns are median paired elapsed savings against each binary's own fallback. All eight comparisons won six of six pairs. Each prototype reused all 108 additional queries and preserved the required payloads. In the last release the paired savings were 691 and 1,352 ms. These comparisons do not rank the prototypes against one another. The highest observed close for six additional readers reached 40.99 ms with separate lifetime locks and 23.25 ms after the rewrite change. The latter's ordinary fallback control also had a 34.95 ms outlier. Retain the [timing caveat](#how-long-does-closing-take).

### What breaks under contention?

1. **Merge after lookup.** A synthetic lock prevented an eShop reader from saving its filter. The reader retained the shared gate until retry or exit. Three cleanup attempts stalled. A retry preserved its keys, but a normal exit without retry lost 185 keys under same-day pressure.
2. **Reserve before lookup.** Try up to six update files without waiting. Holding one update lock no longer caused that loss. Holding all six forced live fallback. A refused Frontend Lab reader still held the group lock. On day 32 it lost 123 of its own keys and kept every key of an unrelated, closed eShop reader. Closing the refused reader before pressure allowed 128 eShop keys to be reclaimed. Immediate retry after releasing all six reservations parsed one path once and zero on a repeat. One overlapping cleanup attempt also deferred. The isolation probes allowed pending work to settle. They cannot promise immediate reuse.
3. **Separate lifetime locks.** Acquire a lock only for a reserved file. Prefer an existing lease, then a vacant file, then a shared one. The refused reader now lost 110 keys and allowed 155 eShop keys to be reclaimed. An admitted reader kept all its keys while cleanup removed 185 eShop keys. Refill took multiple queries. In three histories a fresh eShop process still parsed 19–25 paths after two return queries. Another process against a copy of each resulting store reused all 567.
4. **Replace stale ownership.** Hold the reader's first update lock and repeat the same lookup. It takes the now-vacant second file. An early return on unchanged keys left the previous owner's active filter byte-identical. Day-32 pressure reclaimed zero eShop keys. Always writing the filter when a reader first acquires an idle file restored reclamation of 185 keys while the active reader stayed warm.

### Where does protection still fail?

Repeat the lifecycle probes after the rewrite change. Two suspended readers kept all required keys while 17 closes removed 1,088 rows. Separate clean exits preserved both views through day two. Killing both readers and advancing to day 32 allowed 110 and 155 keys to be reclaimed.

A synthetic update lock alone leaves the cleanup gate available. Stopping an actual process mid-request held both locks. A second reader answered from warm records, but three cleanup attempts deferred. Killing the stopped process let the next pass remove 64 rows. This distinguishes a suspended in-flight request from an idle session between requests.

With six extra owners already using the six files, a seventh shared the first owner's file. Even after the seventh exited and the clock advanced to day 32, the first owner's lock kept the entire combined set live. Cleanup removed 1,088 other rows but no required eShop keys from that closed view. After the last owner left, one more close cleared all six active filters. This demonstrates release of the filters, without measuring subsequent physical reclamation.

**Decision.** Keep reservation before use and fresh ownership checks for further experiments. Shared filters cannot release an individual reader's contribution while another owner remains. Reject them as a complete solution to saturation. A busy reader can still bypass the cache, an interrupted request can stall maintenance and returning clients can encounter repeated misses. These tests establish no production capacity, cross-store limit or power-loss guarantee.

## Can a returning agent refill the store?

The [saturation probes](#what-breaks-under-contention) left missing records on return. Isolate that cost at `d42b7ce8` on an Intel Mac. Keep the cleaner off. Start each history with the same 3,574 declarations from the [active set](active-readers.md#derive-the-active-set) including all six views. In a private copy, sort the third checkout's required keys by raw bytes and delete every third starting at zero, or delete all its keys. Frontend Lab has 334 keys. eShop has 563 for 567 paths.

Launch a fresh MCP process with index statistics enabled. Ask for `slideDelta` or `GetItemsByIds` four times immediately using `search_code` in declarations mode with limit five. Compare every raw reply with the frozen control and check its path and excerpt against source bytes. Include initialization and shutdown through worker join. Check all surviving rows against the seed, including checksums. Separately restart for one more checked answer and read parse counts. The driver checks raw replies and exit state in memory. Saved stores include the restart.

On the ordinary release, removing 112 Frontend Lab keys produced 112, 159, 22 and 10 parsed paths in one pilot. Removing 188 eShop keys produced 190, 252, 31 and 22. Inserting 800 ms between requests left zero parses after the first request on both projects. An immediate repeat can compete with the previous request's background writes.

### Compare publication policies

Each trial pairs ordinary release `b355bc8da19f` (A) with a private release (B). Binary identifiers are SHA-256 prefixes. Run AB BA BA AB AB BA, reversing project and loss order on alternate blocks. Keep all pairs. For each cell require median paired savings of at least 15% and 20 ms, five wins, at most 10% median paired first-reply regression, fewer total parsed paths on calls two through four, and no increase in total exit gaps or restart parses. Require exact answers and retained data throughout.

1. **Group** (`127fcafaae8f`) stages declaration rows outside transactions. Commit up to 16 rows or 512 KiB of serialized payload together, allowing a larger row alone. Skip failed groups. A separate instrumented build recorded 406 busy SQLite reads and 13 busy group commits in 12 histories. All 12 eventually refilled. These events cannot explain the timing difference by themselves.
2. **Group and retry** (`f5bdeaca97b7`) retries a busy commit once after rollback, with at most 8 ms of requested sleep across a worker. It holds the writer lock during sleep. Foreground reads and writer acquisition still have zero wait. Both prototypes leave explicit preparation policy and declaration keys unchanged. Editing `search.rs` rotates the lexical fingerprint. These trials measure declarations only.

| Trial | Project | Keys removed | Savings | Paired ms saved | Wins / 6 | Repeat parses A → B | Exit gaps A → B |
|---|---|---:|---:|---:|---:|---:|---:|
| Group | Frontend Lab | 112 | 14.29% | 74.54 | 5 | 1,103 → 591 | 2 → 0 |
| Group | Frontend Lab | 334 | 21.04% | 217.39 | 6 | 3,523 → 2,256 | 54 → 0 |
| Group | eShop | 188 | 18.49% | 141.30 | 6 | 1,766 → 476 | 1 → 0 |
| Group | eShop | 563 | 27.61% | 389.27 | 6 | 5,714 → 3,051 | 132 → 0 |
| Group and retry | Frontend Lab | 112 | 15.92% | 80.67 | 5 | 1,099 → 443 | 5 → 0 |
| Group and retry | Frontend Lab | 334 | 24.92% | 257.49 | 5 | 3,496 → 2,059 | 54 → 0 |
| Group and retry | eShop | 188 | 22.91% | 172.49 | 6 | 1,809 → 217 | 0 → 0 |
| Group and retry | eShop | 563 | 27.78% | 391.57 | 6 | 5,511 → 2,806 | 99 → 0 |

Grouping alone missed the Frontend Lab partial-loss gate. The second trial passed all four single-client cells with at most 1.85% first-reply regression. Restart parses matched exit gaps in aggregate per cell. Each trial checked 120 answers per arm. The trials compare each policy against ordinary writes and cannot isolate the benefit of retry.

Separately hold the writer lock or a SQLite read transaction through shutdown, disable caching, or start fully warm. Each control left the starting declarations unchanged. An unrestricted process then restored every missing row. With the transaction held, shutdown after the answer took up to 135.4 ms on the retry build. The sleep allowance bounds deliberate delays only.

### What changes with concurrent agents?

Use the second trial's binary pair, stores and query sequence. Release three or six clients from a barrier against **one checkout and one store** per history. Alternate the order of the eight cells by reversing the project, loss and client order together between blocks. Keep the same six paired blocks and check one independent restart per history. Require exact answers and retained data, no increase in cumulative exit gaps or restart parses, and at most 10% median paired regression in each timing per cell. Measure elapsed time from barrier release through last exit and take the maximum client launch-to-first-reply time in each history. Negative changes mean faster.

| Project | Removed | Agents | Last exit | Slowest first reply | Exit gaps A → B | Restart parses A → B |
|---|---:|---:|---:|---:|---:|---:|
| Frontend Lab | 112 | 3 | −27.46% | −9.27% | 3 → 0 | 3 → 0 |
| Frontend Lab | 112 | 6 | −13.10% | +3.87% | 6 → 0 | 6 → 0 |
| Frontend Lab | 334 | 3 | −22.56% | −3.50% | 48 → 0 | 48 → 0 |
| Frontend Lab | 334 | 6 | −18.78% | +3.30% | 157 → 0 | 157 → 0 |
| eShop | 188 | 3 | −23.91% | −3.64% | 5 → 0 | 5 → 0 |
| eShop | 188 | 6 | −17.91% | −1.11% | 51 → 0 | 52 → 0 |
| eShop | 563 | 3 | −36.50% | −0.49% | 38 → 0 | 38 → 0 |
| eShop | 563 | 6 | −21.98% | +0.95% | 184 → 112 | 186 → 112 |

All eight interference checks passed with 912 exact answers per arm including restarts. After full eShop loss with six agents the private candidate still left 14, 88 and 10 keys absent in three histories. Duplicate paths can increase restart parses beyond missing keys.

**Advance grouped publication with bounded retry to a product test.** Preserve live fallback. A successful answer cannot guarantee a complete store. Recheck the exact implementation and its interaction with explicit preparation before retention. This experiment excludes divergent roots, the cost of cleanup itself and any expansion to relationship storage.

## Merged declaration refill replay

**Retain bounded background writes in [#822](https://github.com/mortenbroesby/astrograph/pull/822).** After a worker has requested 8 ms of sleep, it can still yield once and retry a rolled-back busy commit for each later group. A failed insert or a different commit error ends that group's attempt. Explicit preparation retains its own retry limits. This improves recovery from missing declaration rows. Automatic cleanup remains disabled.

### Why keep the retry after the sleep budget runs out?

At `83bf7022` the first series passed, including 63 missing keys versus 159 for ordinary writes after full eShop loss with six agents. The first driver checked data in memory and saved only post-restart stores. Independent verification required stronger evidence. A full repeat preserved every raw answer and copied each database after shutdown before the restart, outside the timed interval. All 2,064 replies matched. The six-agent eShop comparison failed with **62 missing keys versus 35**, with the same counts for restart parses. The prior code stopped retrying entirely once the worker spent 8 ms. A regression test reproduced the missing retry. The timing trials do not isolate its contribution.

The revised candidate `86c813a6` passed all twelve comparisons. Paired single-client savings for partial and full loss were 20.30% and 24.19% on Frontend Lab and 21.87% and 27.95% on eShop. With six agents after full loss, the revised release left 15 keys missing versus 264 on Frontend Lab and 184 versus 399 on eShop. Independent verification checked the inputs, driver hashes, raw answers, source bytes, exit and restart stores and recalculated the gates.

### What survived the merge?

Rebuild `1047a77d` from the merged tree with Cargo locked and offline. Its Intel Mac release matched the reviewed executable byte for byte (`74b551f09eb5`). Repeat the [single-client](#compare-publication-policies) and [concurrent](#what-changes-with-concurrent-agents) protocols against `31245a9a` (`b355bc8da19f`). Keep all pairs. The merged replay checked 2,064 raw answers across 144 histories including restarts and verified all surviving records and checksums before and after restart.

| Project | Removed | Paired savings | Paired ms saved | First reply change | Repeat parses A → B | Exit gaps A → B |
|---|---:|---:|---:|---:|---:|---:|
| Frontend Lab | 112 | 19.69% | 106.72 | −0.03% | 1,203 → 508 | 4 → 0 |
| Frontend Lab | 334 | 26.43% | 279.89 | +0.03% | 3,653 → 2,081 | 127 → 0 |
| eShop | 188 | 21.95% | 169.33 | +4.02% | 1,945 → 404 | 1 → 0 |
| eShop | 563 | 27.76% | 391.61 | −0.46% | 5,957 → 3,184 | 215 → 0 |

All 24 single-client pairs finished faster on the merged build. Restart parse totals matched exit gap totals per cell. For the concurrent controls, negative changes mean faster.

| Project | Removed | Agents | Last exit | Slowest first reply | Exit gaps A → B | Restart parses A → B |
|---|---:|---:|---:|---:|---:|---:|
| Frontend Lab | 112 | 3 | −28.55% | +0.63% | 26 → 0 | 26 → 0 |
| Frontend Lab | 112 | 6 | −9.26% | −3.07% | 48 → 27 | 48 → 27 |
| Frontend Lab | 334 | 3 | −26.74% | −3.43% | 66 → 17 | 66 → 17 |
| Frontend Lab | 334 | 6 | −19.33% | +2.91% | 407 → 33 | 407 → 33 |
| eShop | 188 | 3 | −26.93% | +7.55% | 3 → 0 | 3 → 0 |
| eShop | 188 | 6 | −11.62% | −6.89% | 25 → 16 | 25 → 16 |
| eShop | 563 | 3 | −28.21% | +0.83% | 38 → 15 | 39 → 15 |
| eShop | 563 | 6 | −25.86% | −1.44% | 246 → 34 | 248 → 34 |

Across six pairs per cell, remaining gaps varied substantially. A slower first answer remains possible. Holding a read transaction delayed merged shutdown after the answer by up to 188.29 ms. The writer lock stays held during retries. Keep live fallback and measure tail latency under actual pressure before enabling cleanup.

The merged worker recovered after termination. Pause a Frontend Lab writer holding the lock and start explicit preparation. Resuming the writer preserved partial coverage with 328 reused and six unprepared paths. Resetting while stopped required 334 new parses on the next search and zero on the following one. The public worktree suite, native stdio and selected-source checks passed with one filesystem-dependent skip in the worktree suite. The [hosted checks](https://github.com/mortenbroesby/astrograph/actions/runs/49786639490) covered both Mac architectures. The timing comparison used one Intel Mac.
