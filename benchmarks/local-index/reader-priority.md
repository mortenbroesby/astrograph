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
