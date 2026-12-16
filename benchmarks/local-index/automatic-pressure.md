# Can cleanup run when agents finish?

**Record recent demand before a reader releases its view.** In a private Rust prototype, saving it only on a successful cleanup pass lost 30 recently used keys in each first six-agent burst. Saving it in each reader's own slot preserved all 1,796 required keys across nine bursts. Source answers alone hid the difference.

## Pressure protocol

Use the [six linked views and 3,574 records](active-readers.md#derive-the-active-set) on the same Intel Mac. Start at `d680755e` with the unchanged #806 product. Build private release variants with the [reader filters and per-writer page limit](https://github.com/mortenbroesby/astrograph/pull/806). Use disposable stores, precreated lock slots, a private progress database and one fixed checkout per process. The harness sets a fake day and checks the replies, database and counters. The binary selects and deletes victims itself.

After a successful MCP session joins its warmup worker, or after explicit preparation finishes registering, try one maintenance pass. Keep the closing process's slot protected. Require a nonblocking exclusive gate and zero SQLite busy timeout. Compute occupied pages as page count minus free pages. Freeze these experimental limits before running.

| Control | Setting |
| --- | --- |
| Start / target / maximum declaration pages | 720 / 600 / 792 at 4,096 bytes per page |
| Candidates | At most 256 keys after a persisted binary cursor, wrapping on exhaustion |
| Transaction | At most 64 deletions and 128 KiB of payload |
| Time | Stop selecting candidates after 15 ms including setup. No deadline on filesystem operations or commit |
| Recovery | Below 720 occupied pages within 96 quiet opportunities with two inactive generations per project |

Keep every key matching any live filter. Retain the current and preceding day of demand, conservatively including future buckets on rollback. Skip all such keys during the cursor sweep. This tests coarse grace, not LRU ordering or precise elapsed hours. Progress and deletions commit separately. An interrupted progress update can repeat a scan.

## Concurrent exits

Use three fresh stores per variant. On each, start six clients together, one per checkout. Each sends three successive declaration queries and closes independently. Repeat three bursts on that store. Require byte-identical responses including partial coverage and compare each excerpt against the indicated file. Check the stored keys after each burst and count paths actually parsed.

The first version recorded only the closing filter of the process that won the cleanup gate, keeping up to 16 filters. Other clients could close without recording demand. Just 55 of 162 searches avoided parsing entirely. In the revised version each slot records the process filter and up to two day buckets under the shared gate. Combine same-day bits on slot reuse. An exclusive cleaner checks the live and recent filters, including recent history from unlocked slots. A damaged frame should prevent deletion. Only a changed filter triggers publication in this probe.

| Nine bursts each | Searches with zero parses | Recently used keys absent per burst | Median / slowest burst ms |
| --- | ---: | ---: | ---: |
| Page cap and live filters only | 162 / 162 | 0 | 990.2 / 1,083.4 |
| Save on winning cleanup | 55 / 162 | 16–37 | 929.6 / 1,197.0 |
| Save per reader | 162 / 162 | 0 | 901.0 / 1,554.3 |

Time the slowest client from launch through exit per burst. Compare the revised version with the page cap control in alternating order. The first version ran in an earlier series. The slow outlier and small sample preclude a speed claim.

## Recovery without a manual sweep

Suspend one of six open clients after its first answer. Repeatedly start a seventh client on the original Frontend Lab view, query and close. Cycle its fake day through 32, 1, 365, −1 and 2. In 16 closes the revised version deleted 1,024 records, moving from 792 to 598 occupied pages. The largest pass scanned 147 keys and removed 35,243 payload bytes. Median measured maintenance was 6.19 ms, maximum 6.85 ms. Client close took up to 18.17 ms. Resume and repeat all six queries. Every active record matched, including its checksum. Further closes below threshold deleted nothing.

With all six views closed on day one, eight more closes on day two and one after a clock rollback spared the recent set. On day 32 under pressure, 35 formerly required keys were absent after another pass. A separate forced process exit after deleting rows before commit left all original rows intact. A held SQLite write transaction also prevented cleanup. Both next attempts reclaimed 64 rows. Disabled caching left slots and declarations unchanged. Two explicit preparations each reused 328 Frontend Lab paths and triggered a pass.

The declaration file stayed 3,244,032 bytes long. Occupied pages measure capacity for reuse. Filesystem allocation, journals, reader slots and the progress database need separate accounting.

## What happens when writes outrun cleanup?

Keep the six clients open on day one. Reset the third sibling in each project. Alternate one new session per reset root, Frontend Lab first. The first ten pairs failed to give two fully warm answers. In an extended replay the eleventh pair parsed zero paths on both projects. All 897 new distinct records and all original dependencies were present. Reset the same siblings again. After twelve more pairs the eShop query still parsed 27 paths. At capacity, passes scanned up to 256 records without finding victims. Close the six original clients and advance to day 32. Both projects were warm by the third pair. The source answers stayed exact through the misses.

A separate challenge allowed up to three passes per close. Reacquire the gate only after a useful pass with more than 760 occupied pages and under 10 ms elapsed. Keep the 15 ms selection window across passes. Require two reset replays below 11 pairs, no active losses or warm parses, no more than 10% median burst regression and no close above 30 ms. The two reset replays took six and five pairs. Both schedules preserved all required keys and all 162 warm requests each avoided parsing. Across nine further bursts per option the median rose from 876.3 to 968.0 ms (+10.5%). Maximum close time rose from 22.4 to 42.9 ms. Reject the extra passes on this evidence.

**Keep the single pass for further testing.** The product still has no automatic cleanup. The probes rely on private trusted fixtures and cooperative clients. They do not establish safe slot creation, bounded lifetime metadata under real clocks, cleanup during sustained activity without closes, replacement and reset races, cross-store budgeting or user-visible refill diagnostics. Test a reader-priority trigger that can make progress between requests in long-lived sessions before selecting an architecture.
