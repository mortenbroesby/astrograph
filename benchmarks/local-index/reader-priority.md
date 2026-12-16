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
