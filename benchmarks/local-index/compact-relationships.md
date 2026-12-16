# Which relationship work is worth reusing?

On [Frontend Lab](../../comparisons/jcodemunch/frontend-lab.md), keep testing compact syntax records for repeated impact queries. Reject whole parse trees for the measured single-request workload. Neither experiment changes the shipped index. The workloads differ, so compare each candidate only with its own control.

## A single request

At f11f6718, tracing 45 release-equivalent answers found 656–657 Tree-sitter calls on 333 distinct grammar registration and content pairs per impact request. References made 333–639 calls on 333 pairs. Caller hierarchy made 200–201 with no repeats. This counts opportunities, not time saved.

In a private locked release build, hold at most 384 trees per thread and 1 MiB of aggregate parser input, checking exact bytes on a digest and registration match. Registration addresses only have meaning within a process. For each operation run three passes over the five symbols, alternating candidate order within pairs. Start and stop a fresh MCP server per request with disk caching disabled. All 45 paired raw reply hashes matched and all 90 decoded answers matched the prior baseline.

| Operation | Median paired wall saving including exit | Faster pairs | Median paired peak RSS increase |
| --- | ---: | ---: | ---: |
| References | 10.8% | 12/15 | 121% |
| Callers | −3.6% | 0/15 | 89% |
| Impact | 10.9% | 15/15 | 118% |

Require at least 15% and 20 ms saved, 12 wins and at most 25% memory growth per operation. All failed. A limit on input bytes did little to bound tree memory. This measures the whole process without a cache hit counter.

## Ten queries in one session

At [95eaa9c2](https://github.com/mortenbroesby/astrograph/commit/95eaa9c2aa9b874aee6f8104189198c190a64194), change only the [initial scheduling scan](../../src/call_impact/frontier.rs) in a private source export. Run on Intel macOS 13.7.8 with Rust 1.90.0, locked release builds and disk caching disabled. Use the full 566-file export at Frontend Lab revision `1f7ac856af8054cdc1fedd9a9d54637fb2415771`.

- **L** uses the ordinary release.
- **B** extracts and applies a compact record each time. It holds flags, visit costs, statement offsets and byte ranges for module specifiers and import or forwarding names.
- **M** also keeps valid records on the server thread by dialect and BLAKE3 of current bytes. Discovery, path resolution, binding and proof stay live. A hit grants no additional traversal budget. Each process starts empty.

The experiment caps admission at 1,024 entries and an estimated 64 KiB per record. It has no eviction policy. The 327 admitted records accounted for about 206 KB of estimated capacity before map and allocator overhead. This sample cannot establish a production memory bound.

Run six blocks in order LBM, BML, MLB, MBL, BLM, LMB. Each letter starts a fresh stdio server. Ask `find_call_impact` at depth one for focusKey, createWalkthrough, subtitleNavigation, validateName and playbackHint, then repeat in order. Include initialization in the first answer and exit in the total. Exclude grading. Require at least 15% and 20 ms median paired total savings against L, five wins and at most 25% median paired peak RSS growth. Both experiments set limits of 30 seconds per call and 512 MiB per process.

| Median per route | First (ms) | Next nine (ms) | Total (ms) | CPU (s) | Peak RSS (bytes) |
| --- | ---: | ---: | ---: | ---: | ---: |
| L | 1,097 | 9,375 | 10,480 | 10.33 | 19,818,496 |
| B | 1,103 | 9,333 | 10,448 | 10.30 | 19,847,168 |
| M | 1,096 | 6,918 | 8,030 | 7.91 | 21,047,296 |

M won all six blocks against both controls. Within pairs it saved a median 2,444 ms (23.33%) against L and 2,441 ms (23.37%) against B. Peak RSS grew 6.52% against L. First answers split 3/6 with 0.41% median savings. The next nine saved 26.11%. All 180 answers matched corresponding reply hashes and decoded baseline results. Coverage stayed partial with the same three named caller sites. There was no recall gain.

The ordinary and experimental SHA-256 hashes follow in that order.

```text
c2b3a6dfecf5f6e615c103bc27cde30c18fc2305d54bfc65afa9551f99077098
ccf1c0a4cd0d4b30fec8863d6947ad88fc8fe27d738f956ad399f959da252026
```

## What follows another agent?

Run three persistent clients, then six, evenly distributed over three linked checkouts. Query playbackHint concurrently within each round. Compare with a fresh ordinary server per root per round. Make changes between rounds.

1. Start clean. Each client extracts 327 valid records. Six invalid inputs stay live.
2. Redirect the second checkout's canvas-tv navigation import with a same-size edit and restore its timestamp. Only its clients extract one new record and reuse 326.
3. Commit that edit on a new branch. Apply identical bytes privately in the third checkout. Its clients each extract the change again.
4. Switch the second checkout back to the original revision and break syntax in the third. The third reuses 326 records and has seven invalid inputs.
5. Return the second to the edited branch and restore the third.
6. Restore all three. Every client reuses 327 records.

All 54 replies matched the 36 live controls. The edited or broken importer lost its caller, and the unchanged sibling retained its original result. Separate probes covered cold restart, identical importer and barrel bytes with different local providers, redirects, addition, deletion and restoration. A focused sweep compared remaining budgets 0–99 against the live walker. The impact pressure suite also passed.

Six cold clients still performed 1,962 extractions. This motivates testing transfer between processes. Keep current membership and resolved edges local. The rounds do not cover mutation during a query, interrupted publication or reader-safe cleanup. This JavaScript and TypeScript result cannot satisfy the [.NET and shared storage gates](../../engineering/backlog/174.md#retrieval-roadmap) or held-out qualification.

## Can new agents inherit the first agent's work?

Test a private transfer on the same export with one experimental binary across all three routes. A producer serializes valid records in key order as JSON, writes a new file and syncs it before answering. The harness delivers a BLAKE3 digest separately to each follower, which checks at most 1 MiB plus one overflow byte before decoding. This assumes a trusted producer and pin. It cannot establish trust in an arbitrary local cache.

The 202,052-byte snapshot supplied 327 records to every new reader. Missing, truncated, oversized and valid JSON with one record removed all caused live reconstruction of 327 records with the same answer. Repeat the six rounds above with a separate seed before each group. Each client reads the same snapshot independently. No private changes flow back to the file.

For timing, ask each agent for playbackHint once. Place one or two agents in each linked checkout. Include the producer among the measured agents. Compare three launch orders.

- **A** starts all agents concurrently from empty memory.
- **B** waits for one agent to finish, then starts the rest concurrently from empty memory.
- **C** uses B's order with snapshot transfer.

Use ABC, BCA, CAB, CBA, BAC, ACB for each group size, alternating group size order. Measure elapsed time from dispatch to last exit including setup, transfer and answer checks, summed server CPU and the largest individual peak RSS. Exclude fixture and driver setup. Apply the ten-query timing thresholds separately per group size against B for staggered reuse and against A for requiring a wait.

| Agents | Route | Median elapsed (s) | Median summed CPU (s) | Median maximum RSS (bytes) |
| ---: | --- | ---: | ---: | ---: |
| 3 | A | 1.794 | 4.56 | 19,161,088 |
| 3 | B | 2.467 | 3.61 | 19,197,952 |
| 3 | C | 2.125 | 2.98 | 19,331,072 |
| 6 | A | 3.082 | 10.20 | 19,138,560 |
| 6 | B | 3.762 | 9.58 | 19,230,720 |
| 6 | C | 3.016 | 7.35 | 19,361,792 |

All 162 timed replies shared one raw hash and matched the decoded baseline. The separate inherited histories matched all 54 answers against 36 fresh controls. Every reader started with zero extractions. Only clients seeing new valid bytes extracted a record. The altered checkout reused the original on revert.

**Reject a mandatory wait.** Compared with A, C cost a paired median 353 ms (20.35%) at three agents and saved only 18 ms (0.59%) at six, winning one and four blocks respectively. Summed CPU fell by 35% and 28%, which did not translate into the required latency benefit.

**Keep testing opportunistic reuse.** Compared with B, C won all six blocks at each size. At three it saved 337 ms (13.76%), below the 15% floor. At six it saved 694 ms (18.72%) with 0.75% paired peak RSS growth, passing this staggered case. Test reading a ready snapshot with live fallback on a miss. The timed groups were clean. Edits were correctness checks only. This experiment does not measure asynchronous publication, maintenance or daemon overhead.

Transfer binary SHA-256 `f22afca55de04a56d634c65d337c82f03af5837fd414502092c31d0d69091b36`.

The [simultaneous startup and restart comparison](coordination.md) tests ready records, brief waits and a single snapshot published after delivery. No variant passed at both sizes.

## Do worktrees benefit from sharing changes beyond main?

Replay the [Frontend Lab histories](../../comparisons/worktree-indexing.md#four-alternatives-on-real-history) with the transfer binary above. Ask for validateName impact on main and two linked feature checkouts. Redirect one call in the first feature checkout with a same-size edit, query it, advance main, query the unchanged second checkout, then revert and query the first. Each step opens fresh processes. Compare three cumulative sets of valid records against the same executable with reuse disabled. Rebuild membership, binding and proof every time.

| History | Separate per checkout | Inherit original main, then private | Share all matching content |
| --- | ---: | ---: | ---: |
| Merge 7d515a0 from its two parents | 533 | 209 | 182 |
| Same parents, advance main to 1f7ac856 | 741 | 417 | 401 |
| Keep main at 1f7ac856, features ten commits behind | 970 | 386 | 357 |

These are extraction counts. All 63 comparisons matched the 21 controls in raw reply hash and decoded result. The edit removed the caller and the sibling and revert retained it. Sharing identical feature inputs avoided 14 or 29 extractions on the second feature checkout. This supports sharing syntax beyond a pinned base. It gives no timing or maintenance advantage to a particular representation of checkout paths.

## Should a session also retain reverse lookup entries?

**Rebuild the lookup from compact records.** At [6009d985](https://github.com/mortenbroesby/astrograph/commit/6009d9854606027f1604cfd040982aeb6823a6f7), test a second private optimization on the same host and full export. Keep the prior scan's local provider indices, incoming hints and traversal cost per consumer. Check the root, ordered path roster, current syntax record identity, selection state and available visits before reuse. Recompute package-sensitive work and all binding proofs. Reassemble entries in source order. This tests one in-memory predecessor per client. It makes no claim about persisted joins.

Use one binary for both routes. B rebuilds from batched facts. D also retains reverse lookup entries. Run six pairs alternating BD and DB at each client count, alternating which count goes first. Each route starts a separate producer asking for playbackHint, syncs its snapshot and exits. Start one or two persistent clients in each of three linked checkouts. Each asks the five questions once, then playbackHint after the same-length restored-time import redirect in one checkout and again after restoration. Include producer, pin checks, client startup, edits, answer checks and shutdown. Exclude fixture creation, driver startup and the separate unmodified release oracle. Apply the ten-query thresholds per group size.

| Agents | B median elapsed | D median elapsed | Paired median saving | D wins | Paired peak RSS growth |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 9.633 s | 9.767 s | −1.47% | 2/6 | 0.44% |
| 6 | 17.159 s | 17.228 s | −0.81% | 3/6 | 0.65% |

All 756 client replies and 24 producer replies matched the ordinary release in raw hash and decoded result. Separate diagnostics observed 243 reused contributions on each of four warm questions. A manifest-only redirect changed the package caller while preserving the relative caller. The budget sweep included unresolved imports after review identified excess charges for skipped providers. The corrected build passed the sweep, pressure suite and three- and six-client branch histories. The small timing differences give no evidence of a material saving. Keep the simpler reconstruction and leave shared storage and cleanup qualification open.

Ordinary and experimental release SHA-256 hashes for this comparison follow in order.

```text
2832881b3248a4b348c5d90d5f0a34d989760f5dd9f5a5aa01a7c882fff30ca6
90d4cc67e516ca29234bf72faf25e07a626be56af1fea0202fe051f60a4d1060
```

## Merged session replay

**Retain session syntax reuse for repeated queries.** [#797](https://github.com/mortenbroesby/astrograph/pull/797) implements the initial scheduling scan in [one charged walk](../../src/call_impact/syntax.rs). The session stores compact syntax only. A matching record still incurs the original logical visit costs. Each lookup rebuilds provider choices and verifies current evidence. A different process starts empty.

On the same host, run the ten-query workload above with normal caching enabled, a fresh home and cache directory per server. Alternate base first and candidate first for six pairs. Compare the locked releases of [0ab52f55](https://github.com/mortenbroesby/astrograph/commit/0ab52f55d7d4caf8378d80d3e1ac5a2cc763d2f8) and [93ef226c](https://github.com/mortenbroesby/astrograph/commit/93ef226c8fd50b3be2f301886c2a2a7f1ca18590) including startup and shutdown. Keep the thresholds above. Rebuilding the squash reproduced the reviewed binary byte for byte.

| Median | Base | Merged | Paired change |
| --- | ---: | ---: | ---: |
| First response | 1,087 ms | 1,096 ms | 1.24% slower |
| Next nine | 9,272 ms | 6,917 ms | 25.84% faster |
| Session | 10,362 ms | 8,011 ms | 22.88% faster |
| CPU | 10.22 s | 7.89 s | 22.87% lower |
| Peak RSS | 19,765,248 bytes | 20,789,248 bytes | 5.77% higher |

The merged build won all six pairs and saved a paired median 2,372 ms. All 120 replies matched their raw hashes and decoded expectations. The earlier candidate series saved 23.00%. A repeat retaining private raw captures for independent review saved 23.14%. Keep these series separate. Running the same baseline on both sides saved only 0.10% and failed the gate.

Forcing every admission to miss in a disposable copy failed the reuse assertion with zero hits instead of one. Cargo initially reused that negative test artifact on return. A forced rebuild passed. The [hosted Rust suite](https://github.com/mortenbroesby/astrograph/actions/runs/49692323572/job/153068865482) confirmed the positive control. The local engineering gate failed on a macOS non-UTF-8 filename skip. The [Linux job](https://github.com/mortenbroesby/astrograph/actions/runs/49692323572/job/153068865641) passed that case.

Base and merged SHA-256 hashes follow in order.

```text
2832881b3248a4b348c5d90d5f0a34d989760f5dd9f5a5aa01a7c882fff30ca6
f84af61778b4e764c6d48d82552586b753e086970e95c1d49ae3bb94eee127ab
```

## Excluding unrelated imports

The private experiment supported a bounded MCP session trial for JS/TS `find_references`. The first answer still needs live analysis. On later questions, an unchanged file can often rule itself out before lexical binding. This is separate from sharing records between processes or worktrees.

The private prototype on 07fe5207 read current source and keyed records by BLAKE3 digest with a dialect check. It remembered decoded imported names, unresolved import counts and AST visit costs only after a successful scan without live import resolution or returned references. It bypassed the selected file, possible name matches, active forwarding routes and insufficient visit budgets. A hit charged the original visits. Admission stopped at 1,024 entries or an estimated 512 KiB. The prototype used thread-local state and forced its own admissions even when ordinary caching was disabled. The merged implementation owns its bounded table in the MCP session and honors the cache switch.

On one Intel Mac, we verified the [full Frontend Lab export and labels](../../comparisons/jcodemunch/frontend-lab.md#five-questions). We asked the five questions in table order twice in one fresh MCP process per arm using default reference limits, private homes and no installation. We compared ordinary A with prototype B in AB BA BA AB AB BA order after a separate traced pair. Times include initialization, requests and exit. The ordinary release used the unchanged product from #803. Hashes of the two release binaries start with `81fb0184d4e4` and `16a827240e00`.

| Ordinary cache setting | Median A / B session | Median paired savings | Wins | Median paired peak RSS change |
| --- | ---: | ---: | ---: | ---: |
| Disabled, prototype forced | 7,991 / 2,866 ms | 64.1% | 6/6 | +0.38% |
| Enabled | 8,010 / 2,842 ms | 64.5% | 6/6 | −0.40% |

With normal caching the first response including startup regressed 0.35% by paired median. The remaining nine improved 72.7%. All 120 timed candidate replies matched ordinary bytes and decoded controls. Every question remained partial. Twelve of fourteen labeled sites were returned, still missing the two workspace uses of `focusKey`. Faster exclusion gives no coverage credit.

Separate linked-worktree checks matched ordinary replies across alias edits with restored timestamps, branch switches, a duplicate untracked importer and deletion, an added and redirected barrel, malformed syntax, recovery, restart and the unchanged sibling. The [release and negative controls](../../openspec/changes/index-verified-relationships/tasks.md#reference-session-replay) applied separately to the product implementation. This trial establishes neither safe cross-process persistence nor a benefit on prepared C# references.

### Merged reference replay

Retain the session optimization from [#810](https://github.com/mortenbroesby/astrograph/pull/810) for repeated questions. Both locked release builds, reviewed `67d57b37` and merged `f6c667b7`, produced the same binary (SHA-256 prefix `b355bc8da19f2dcd`). Compare each with `82c843a1` (`81fb0184d4e4151b`) using the six paired orders above, normal caching and the same Intel Mac. Each session includes initialization and shutdown.

| Release | Median baseline / candidate | Median paired savings | Wins | Median paired peak RSS change |
| --- | ---: | ---: | ---: | ---: |
| Reviewed | 8,029 / 2,848 ms | 64.48% | 6/6 | +0.10% |
| Merged | 7,967 / 2,829 ms | 64.45% | 6/6 | −0.11% |

In the merged replay the first request including startup cost 9 ms more by paired median. The following nine saved 5,144 ms together. Both series reproduced all 60 baseline replies each, including exact source endpoints and partial coverage. The same two workspace sites remain missing.

The [hosted tests](https://github.com/mortenbroesby/astrograph/actions/runs/49730250728/job/153194403986) covered changed bytes, dialect separation, lookup cutoffs, capacity and a linked sibling. The rebuilt release passed the linked-worktree test again. A disposable build that rejected every admission failed the expected hit assertion. A separate trace of three eligible lookups saw one admission and two hits with caching enabled and zero probes with it disabled. Current source discovery and live resolution remain required. This result gives no credit toward cross-process sharing, automatic cleanup or prepared C# acceleration.

## Prepared compiler references

Keep the current live verifier. The [Frontend Lab result](#merged-reference-replay) depends on avoiding unrelated binding work. In a separate [C# timing probe](https://github.com/mortenbroesby/astrograph/pull/808), Tree-sitter parsing accounted for 4.2–4.4% of repeated lookup time. Verifying sources and build inputs took 69–73%. A syntax cache alone would leave that work in place.

### What can an existing preparation save?

Use the [Catalog.API preparation protocol](../../openspec/changes/archive/2026-12-15-consolidate-tree-sitter-analysis/stories/dotnet-project-binding.md) and `MapCatalogApi` in `src/Catalog.API/Apis/CatalogApi.cs`. On Intel macOS, each existing eShop receipt covered 1,111 files and no external inputs. The two manifests differ in `GlobalUsings.cs` and a workflow file. Compare each root only against its own ordinary control. The original reports one prepared reference in `Program.cs` line 26. The edited answer remains partial with zero returned. It cannot prove absence.

Two private builds at `1249544f` retained discovery, bounded reads, content digests and final metadata checks. **Reuse the stamp** passed the initial path metadata to the reader instead of looking it up twice and preallocated up to 32 KiB per read. **Use the handle** also replaced the initial regular-file path stamp for checkout files with metadata from the opened descriptor and checked the read length. Both kept the Unix no-follow and nonblocking flags. Release SHA-256 prefixes were `b355bc8da19f` for ordinary, `68c92301b957` for stamp and `20e181ac9f9f` for handle.

| Private change | Original | Edited | Three clients | Six clients |
| --- | ---: | ---: | ---: | ---: |
| Reuse the stamp | 15.10% (5/6) | 14.43% (6/6) | 13.6% (6/6) | 19.43% (5/6) |
| Use the handle | 22.72% (5/6) | 27.63% (6/6) | 13.11% (4/6) | 20.42% (5/6) |

Cells show median paired elapsed savings and wins. For each change, compare ordinary A with variant B in AB BA BA AB AB BA order. For single clients, discard one warmup pair per checkout. Start a fresh MCP process with private home and normal caching per arm. Issue ten successive requests, including launch and shutdown in totals. Require at least 15% and 20 ms median paired savings, five wins and at most 25% median peak RSS growth on **each** root. The stamp variant missed the edited threshold.

For each concurrency level, release the clients together, alternating the two roots by client and pair. Pipeline three requests per process and time first launch through last exit. Require five wins and no median regression. These are simultaneous readers of two existing preparations. The handle variant missed the three-client win count. All 282 measured candidate responses per variant matched baseline bytes and decoded controls. Every process stayed below 27 MiB peak RSS. The original compiler setup logs sum to roughly 230 and 187 seconds respectively. Those historical costs are excluded from the table. These results cannot qualify a preparation-inclusive benefit or shared storage.

### Why keep the pre-open check?

Both variants rejected same-size restored-time changes outside the selected source, missing and additional files, symlinks, wrong roots, stale external inputs and corrupted compiler evidence on disposable copies. An instrumented handle build paused before opening or after reading `README.md`. At both points a same-size edit, same-byte replacement, symlink, FIFO or new file withheld the answer. Unchanged controls succeeded.

Rejecting the answer does not prevent opening a replacement special file before confirming its type. Preserve the pre-open regular-file check, descriptor validation and final live checks. No change was adopted. Linux behavior, independent compiler setup and a held-out checkout remain unqualified.

### Is checking manifest membership the expensive part?

**Keep the current verifier.** At `02a3fbb5`, repeat the same protocol with a private release (`b0762023fc04`) that combines stamp reuse with a Rust `HashMap` for detecting duplicate manifest paths and removing encountered paths. Source lookup and reference ordering still use ordered maps. The pre-open file check, descriptor validation, live digests and final stamps remain in place. The ordinary and stamp binaries above have unchanged source and build inputs in Git across these revisions.

| Paired comparison | Original | Edited |
| --- | ---: | ---: |
| Combined vs ordinary | 14.9905% · 184 ms · 6/6 | 16.0926% · 190 ms · 6/6 |
| Combined vs stamp reuse alone | 1.22% · 13 ms · 5/6 | 4.20% · 44 ms · 6/6 |

Read each cell as median paired elapsed savings, median milliseconds saved and wins. The extra change had to save time and win at least five pairs on each root. It did, but the combination fell just below the 15% threshold on the original checkout before rounding. Six pairs cannot distinguish such a small gap reliably. The decision follows the threshold set before timing. Retain the finding that membership alone contributed little on these receipts.

Against ordinary lookup, three clients saved 12.65% (6/6) and six saved 13.87% (5/6). Median paired peak child RSS fell in all four comparisons against ordinary. All 402 measured candidate replies across the three series matched their paired responses and decoded controls. Ten separate Frontend Lab `slideDelta` reference replies matched the ordinary release and frozen control.

On a disposable copy, 18 paired checks included reordered, duplicate, missing and noncanonical manifest entries. Seven returned prepared evidence and eleven returned unavailable. A separate diagnostic build paused after capturing the path stamp, immediately before or after the bounded read. Both unchanged controls succeeded and all ten interventions described above returned unavailable. The timing excludes compiler setup. Neither this result nor the [session experiments](coordination.md) establishes that the same reusable relationship work exceeds the threshold on both projects.

## Can a second agent inherit import analysis?

**Retain the session table. Keep the cross-process version experimental.** On Frontend Lab, a second agent's first reference lookup fell from 882 to 306 ms. With both sessions kept open, total savings were 13.85%, below the 15% requirement. When both agents restarted once, sharing saved 20.90%. Keep the [cross-project gate](../../engineering/backlog/174.md#retrieval-roadmap) in place. The [prepared C# measurements](#prepared-compiler-references) identify a different cost.

### What crossed the worktree boundary

A private Rust release based on `552627f3` reused the [merged exclusion table](#merged-reference-replay). After the first successful response flush, save just the dialect, content digest, decoded import names, unresolved count and charged visit count. Sort the records, authenticate the serialized bytes with keyed BLAKE3, sync a temporary file and publish with a create-only hard link. Two publishers can race. Only one file wins. Read at most 512 KiB plus one byte on the first eligible probe. A missing, oversized or invalid file falls back to live analysis. Keep all session admission limits. The resulting immutable file held 323 records in 72,379 bytes.

Each process still discovers current files and reads its own checkout. Only a matching digest and dialect can rule out a file under the existing scan budget. Resolve possible references live. The benchmark supplied a trusted temporary directory and a random key per trial shared only by its children. The key derivation context identified this experimental build. This does not solve key distribution, compromised writers, generation resets, crash cleanup or reclamation. No production format or background service changed.

### Staggered handoff

On one Intel Mac, use two linked roots at Frontend Lab tree `48cf57078af22a87803f92059ccc4e4478211380`. Ask the [five reference questions](../../comparisons/jcodemunch/frontend-lab.md#five-questions) in order, first on the original root and then on the peer for each question. On the peer redirect the import in `gallery/demo-kit/focus.test.ts` from `./focus.ts` to `./focuz.ts` with the original size and modification time. After five rounds restore the peer and repeat `focusKey` on both. Use normal caching and a private home per process. All arms start empty.

P keeps both public MCP sessions open. S keeps both experimental sessions open. R and F restart the public and experimental processes respectively on every request. Use PSRF, SFRP, RFPS, FRSP, PRSF and FSRP in order. Charge key creation, process startup, initialization, all twelve queries, publication and exit. Exclude fixture edits and grading. Require at least 15% and 20 ms paired median savings and five wins in six for both matched comparisons. Reject first-response increases above both 10% and 20 ms, paired median peak RSS growth above 25% or any process reaching 512 MiB.

| Comparison | Median total A → B | Paired savings | Wins | First peer reply A → B |
| --- | ---: | ---: | ---: | ---: |
| Persistent P → S | 3,957 → 3,425 ms | 13.85% | 6/6 | 882 → 306 ms |
| Restart every call R → F | 10,288 → 4,008 ms | 60.96% | 6/6 | 882 → 312 ms |
| Persistent P → restart F | 3,957 → 4,008 ms | −1.32% | 1/6 | 882 → 312 ms |

Neither matched comparison regressed first delivery or median peak memory. A fresh process with a shared file still lost to an ordinary continuing session in five of six pairs.

### Two simultaneous agents with one restart each

In a separate follow-up, start both roots at a barrier for each round. Close both sessions after the third question, reopen before the fourth and close after the sixth. Compare public A with experimental B in AB BA BA AB AB BA order. Include setup and sum each round from earliest start through last response or required exit. Use the same thresholds and measure slowest delivery for the first round. Neither first request inherited records. Each trial published once and both restarted processes loaded the file. The first round cost 953 → 961 ms and the restart round 960 → 346 ms. Totals were 2,908 → 2,296 ms with six wins and 595 ms paired median savings. Paired median peak RSS fell 2.79%. This follow-up does not replace the staggered test.

All 288 staggered and 144 simultaneous responses matched the ordinary controls byte for byte, including local source excerpts, lines and ranges. All remained partial. The same two workspace sites for `focusKey` remain missing. Fifteen additional comparisons covered creation, inheritance, wrong key, disabled storage, changed bytes, truncation, oversize, removed import names with the original tag, restored-time edit, sibling isolation, branch changes, duplicate untracked importer, deletion and revert. No held-out project was used.

| Private artifact | SHA-256 |
| --- | --- |
| Public release from #832 | `ea089f2d164db06098193b863ef31a0502f36810743d71ddb86749d7850ee9dd` |
| Experimental release | `b77492caccee7c1688e5f3429495346847ab8957f2e341b3daf7de8e9f219dd4` |
| Staggered series including control | `fe14a3b34e98215297702408a5d1db6d6a6ad466184e27de5898b7edabea5b38` |
| Additional controls | `15af71570cdb97674706045b0556075be3943ea06296f818c9c6c75a2d6530e3` |
| Concurrent restart series | `8f3ee55b27a3d1b431a40e64915798c5bb984df8810a266526ea66339abb0d3f` |

## Can one verified method span survive a repeat question?

**Trial a single session-local span for prepared C# references. Keep the existing checkout walker.** In private releases on `83543ef1`, the combined change saved 21% on each eShop root. Only about 6% came from avoiding repeated syntax extraction relative to the input optimization alone. This does not qualify shared storage under [R5](../../engineering/backlog/174.md#retrieval-roadmap).

Use the [prepared compiler reference protocol](#what-can-an-existing-preparation-save) with the same two independent receipts, source controls and Intel Mac. Compare each variant against the public [#832](https://github.com/mortenbroesby/astrograph/pull/832) release A and independently against a same-revision rebuild H of the [membership trial](#is-checking-manifest-membership-the-expensive-part). H reuses the initial path metadata, caps initial allocation at 32 KiB and uses a hash map for manifest membership. Keep the pre-open type check, descriptor validation, live digests and final stamps in every build.

- W replaces H’s walker with a stack of indexes into the captured directory stamps. Recheck each directory before listing it. Against A it saved 15.85% on the original and 14.91% on the edited root. Against H it lost 1.60% and 0.05% with one and two wins. Reject W. In a separate instrumented W build, file reads including open and descriptor checks took about 30% of lookup time, initial entry stamps 12–13%, final stamps 10–11% and Tree-sitter parsing 5%. All 22 profiled answers matched W and A.
- M keeps H’s walker. Only for cache-enabled MCP requests, remember one successful unique declaration range under a BLAKE3 digest of dialect, length-delimited method name and verified current source bytes. Repeat all compiler binding, coverage and source checks. Keep CLI lookups live.

Require the original 15%, 20 ms, five wins and memory limits against A. For the added change require positive paired median savings and at least five wins against H per root. Apply the full margin separately against H before attributing a material gain to syntax reuse alone. Six paid pairs per cell include startup and exit, excluding production of the existing compiler receipts.

| Ten requests | Median baseline / M | Paired median saving | Wins |
| --- | ---: | ---: | ---: |
| A, original | 1,238 / 976 ms | 21.41% · 265 ms | 6/6 |
| A, edited | 1,179 / 930 ms | 21.14% · 249 ms | 6/6 |
| H, original | 1,037 / 981 ms | 5.93% · 61 ms | 6/6 |
| H, edited | 989 / 925 ms | 6.21% · 61 ms | 6/6 |

For two simultaneous readers, one per checkout, M saved 16.33% against A with five wins. Three and six clients saved 18.12% and 17.79% with six wins each. Peak child RSS stayed below 27 MiB for M. Each of W and M matched all 438 paid responses across both single-client comparisons and the three concurrency levels. Ten additional Frontend Lab `slideDelta` reference replies per variant matched A. This is a correctness control only.

On disposable copies M matched A across 18 input and artifact cases and nine more membership checks including the 16,000-entry boundary. Pausing an instrumented M before and after the read preserved both unchanged controls and withheld all ten changed results. A separate ten-request session alternated method names, damaged the artifact, changed source with restored time, updated the manifest digest for a renamed or duplicate method and restored the original. The synthetic manifest edits test refusal only. The ordinary, M, traced and cache-disabled traced runs returned identical answers. The enabled trace saw five misses and three hits. Two requests stopped before syntax lookup. With caching disabled all eight eligible requests bypassed reuse.

| Release | SHA-256 |
| --- | --- |
| A | `ea089f2d164db06098193b863ef31a0502f36810743d71ddb86749d7850ee9dd` |
| H | `3fd34d454098c49f7ec191f13e2f570ec0707d2cb34df533b93e593395293f74` |
| W | `fc0635cf0103f2bcc55f0b7cb73da19b40a3f602acc2992eb8bb3bed3e803e53` |
| M | `02d80143c15522e907ee785fb7b0f9514406eff14aaee8c5b20ede9d8387b70b` |

### Merged prepared method span replay

**Retain [#839](https://github.com/mortenbroesby/astrograph/pull/839) for repeated prepared C# questions.** On the merged release, two agents on separate eShop checkouts finished in 371 ms versus 449 ms for the prior release. Each agent asked three questions. They shared no method cache. The gain includes cheaper input checks and manifest membership. The [isolated syntax trial](#can-one-verified-method-span-survive-a-repeat-question) attributed only about 6% to reuse of one span. Keep cross-process relationship storage gated.

Compare the locked release of `cc0cd242` (A above) against `e31576c9` and independently against the rebuilt squash `03c9f9e8`. Both newer revisions have tree `670ac1bd4678a2b8bfd4c8e99480ff7714ebfb3f`. Both binaries have SHA-256 `750107187977c4c61ccbd842c6b169674af63496cb724b5c0245f2075683aac8`. Use Rust 1.90.0 and `cargo build --locked --offline --release` on Intel macOS.

Repeat the [two-checkout protocol](#what-can-an-existing-preparation-save) with the [predeclared limits](../../openspec/changes/index-verified-relationships/tasks.md#prepared-method-span-replay). Charge startup through exit with both compiler preparations already present. Alternate AB BA BA AB AB BA after one discarded warmup pair per single-session checkout. Use those six orders without warmup for simultaneous clients. Report median times for each arm and the median of paired savings separately.

| Workload | Candidate savings | Merged replay A / merged ms | Merged savings | Wins | Peak RSS change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original, ten calls | 21.15% | 1,242 / 976 | 21.44% | 6/6 | −3.69% |
| Edited, ten calls | 22.02% | 1,189 / 932 | 21.52% | 6/6 | −4.35% |
| Two agents | 18.03% | 449 / 371 | 16.84% | 5/6 | −0.69% |
| Three agents | 19.29% | 595 / 498 | 16.96% | 6/6 | +0.93% |
| Six agents | 18.47% | 1,111 / 901 | 18.59% | 5/6 | +0.27% |

Both comparisons matched 318 paid responses per arm byte for byte, comprising 120 sequential and 198 simultaneous replies. Peak child RSS stayed below 27 MiB on the new builds. The original returned the prepared site on line 26. The edited response stayed partial with no returned sites. Ten additional Frontend Lab slideDelta replies per build matched A. These checks do not establish completeness, compiler setup savings or performance on an unseen project.

Run `cargo test --locked --bin astrograph compiler_references`. In separate candidate copies force the digest comparison to miss, then omit the name length and bytes from the digest. The first mutation recorded zero hits instead of one. The second returned the same range for different methods. CLI and MCP refused stale evidence. Enabled and disabled sessions preserved the controls for method changes, duplicate definitions, artifact corruption and recovery. The independent verifier required live trials after two incomplete evidence reviews. With the pinned sources and existing compiler receipts available read-only, the verifier measured 21.26% and 21.82% single-session savings and six two-agent wins.

### When a method keeps its bytes but changes owners

For [story 1.4](../../openspec/changes/index-verified-relationships/tasks.md), repeat the public [prepared method regression](../../rust/tests/worktrees.py#L2780) and challenge owner identity separately. In two linked, prepared Git worktrees with shared cache storage, create `sample.ts` with these lines, CRLF and a final newline.

```ts
// æ
class ParcelA {
  size() { return 1; }
}
class ParcelB {
  size() { return 2; }
}
```

Open an MCP session per checkout. Match CLI and MCP outlines, declaration search and selected reads for both methods. Check parents and half-open byte ranges [26, 46) and [70, 90). Exchange just the two class names in one checkout and restore its timestamp. Both old handles must become stale without excerpts, even though the methods have identical bytes at their old offsets. Verify both new parents, method bytes and line numbers. Check the original sibling again. Repeat after restarting both sessions. Replace the final closing brace with a space, restore the timestamp and require partial coverage in both outline and search before and after restart. Revert and verify both trees again.

A, the candidate and the rebuilt squash passed. A deliberately unchanged owner expectation failed on the first edited method. In a separate history alternate the two committed versions four times with Git switch, restoring the timestamp after each switch. Synchronize both agents before reading, reopen both sessions between switches and check handles on both sides. Only handles in the switched checkout went stale. These public probes establish current ownership for this fixture. They exercised the existing product without a shared relationship store.

## Should explicit preparation collect import facts for both agents?

**Defer the extra worker.** On [Frontend Lab](../../comparisons/jcodemunch/frontend-lab.md#five-questions), both agents had a first answer in 986 ms including preparation, down from 1,487 ms on the public release. The worker saved 16.04% overall against that release. But collecting facts during preparation saved only 5.35% overall against sharing after the first response. Both private alternatives missed a decision threshold. Keep the public session table while investigating the cost of the repeated queries.

### Two linked checkouts and one restart

Verify all 566 files at tree `48cf57078af22a87803f92059ccc4e4478211380`. Use a detached checkout A and a linked branch B. Give each arm a fresh private cache and one preparation on A. Start two MCP sessions together. Ask both the five reference questions in order, synchronizing before each pair. Redirect B’s import in `gallery/demo-kit/focus.test.ts` from `./focus.ts` to `./focuz.ts` with unchanged length and timestamp. Run the second sweep in both continuing sessions. Stop B, revert the edit, restart B and run the third sweep with A still open. Include preparation, startup, paired requests and shutdown. Exclude fixture creation, the two edits and grading.

- **P** uses the [ordinary release](#merged-prepared-method-span-replay) at `03c9f9e8`.
- **S** uses the private [two-slot snapshot](snapshot-reset.md) after a successful response flush. Both agents start cold and can publish. Restarted B can load the winner.
- **F** also collects records from checked Tree-sitter trees when staging new declarations. Use the existing reference scan with an empty selection and no forwarding hops. Admit only complete, resolution-independent exclusions. Charge the saved visit counts on reuse. Publish only after successful inventory registration and a generation recheck. This prototype does not backfill an already warm declaration cache.

Run S and F from the same private binary within each series. The first series collects serially. The second hands trees and source to one worker through a one-item blocking queue and joins before command exit. It also enables the same package consideration during collection as a reference request. Both produced identical serialized record bodies and sibling answers on the pinned export. This does not isolate a worker effect on other inputs. Each private arm uses a harness-provided key, private directory and two 96 KiB slots. The public release does not share these records.

Use the six orders PSF, SFP, FPS, PFS, FSP and SPF on one Intel Mac. Require identical replies, at least 15% and 50 ms paired median total savings with five wins, no first-ready regression above both 10% and 20 ms, and at most 10% paired median peak reader RSS growth. Compare each alternative with P and require F to justify the extra work separately against S. Limit requests and preparation to 30 seconds and each child to 512 MiB.

| Series and arm | Setup ms | Both first replies including setup ms | Restarted B first reply ms | Total ms | Paired savings vs P | Paired savings vs S |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Serial P | 493 | 1,486 | 921 | 5,651 | — | — |
| Serial S | 502 | 1,485 | 343 | 5,284 | 6.57% | — |
| Serial F | 900 | 1,255 | 344 | 4,816 | 15.03% | 7.80% |
| Worker P | 492 | 1,487 | 931 | 5,757 | — | — |
| Worker S | 493 | 1,486 | 353 | 5,100 | 11.27% | — |
| Worker F | 627 | 986 | 354 | 4,848 | 16.04% | 5.35% |

Every total-time comparison won six pairs. Times are medians per arm. In the worker series F saved a paired 927 ms versus P and 273 ms versus S. The second sweep on edited inputs was 5.34% slower than P and 13.53% slower than S by paired median. Reader CPU fell from 9.60 to 8.03 seconds against P, while preparation CPU rose from 463 to 875 ms. Peak reader RSS remained below 21 MiB. Median peak preparation RSS rose from 17.02 to 18.74 MiB. Final allocated cache space increased from 484 to 560 KiB. These are final samples, not peak disk bounds.

In a separate instrumented serial preparation, building local bindings accounted for about 290 ms of 372 ms inside the measured scan stages. Exclude instrumentation from the timing comparison. The serialized records and five subsequent sibling answers matched the serial binary.

### Can a private checkout hide a new use?

All 1,080 timed responses matched across builds and arms, including edited and restored evidence. Verify current source slices, line numbers and labelled sites. All responses remained partial. The [two missing workspace uses](../../comparisons/jcodemunch/frontend-lab.md#five-questions) remain missing. Both F processes reused 323 records on the first query from 327 published in 73,307 bytes. S reused none on either first query. Restarted B used a shared snapshot in both private arms.

In each private build separately, remove, truncate or damage the snapshot, then try the wrong key. Check original, edited and restored controls against public replies. Add an untracked `gallery/demo-kit/peer-only.ts` importing and calling focusKey on B while publication is blocked. Require the new site only on B at line 2, bytes [72, 80). Commit it, switch away and back, reset B, reprepare, restart, delete and restore the file. All nine pairs matched P. The first query after reset used zero old records on B while A reused 323. These tests do not establish safe key distribution, resistance to a writer holding the key or automatic reclamation.

Private release SHA-256 values were `f16a0738e16ea641a6746701d7500463895dc589b3bcdc366d9a891cbbb85688` for serial and `3a8eb75d0e0ed0de07807da8283b9f1750b261354bc4c09a37fa3596f446b6d4` for the worker. Both series used Rust 1.90.0 and locked release builds.

## What still repeats during a warm reference search?

**Trial a bounded session table for import spans. Revisit proactive collection on that baseline.** The [two-agent preparation trial](#should-explicit-preparation-collect-import-facts-for-both-agents) left a second parse in [forwarding discovery](../../src/call_hierarchy/reexports.rs). If a source might forward the selected name, this pass parses files containing `import` to find demand for possible providers. It runs before the existing reference exclusion table can help.

In a private build on `17d4d8f2`, keep only top-level import specifier ranges, named value binding ranges, their visit positions and statement visit counts. Key by dialect and digest of current bytes. Bound admission to 1,024 files, 16 KiB per record and 256 KiB variable payload. Recompute target paths, membership, configuration, selected names and forwarding decisions every time. The impact scheduler uses a different traversal. Reference discovery charges all nodes including punctuation only when a possible provider is relevant.

### Session comparison

Use the preceding [two-worktree protocol](#two-linked-checkouts-and-one-restart) with the public binary P and the private session build D. Run PD DP DP PD PD DP. All times below are medians in milliseconds. Savings are medians of paired differences expressed as a percentage of the earlier arm.

| Arm | Preparation | Both first replies including setup | Edited sweep | Restarted B first reply | Total |
| --- | ---: | ---: | ---: | ---: | ---: |
| Public | 533 | 1,539 | 1,239 | 923 | 5,671 |
| Session spans | 503 | 1,496 | 367 | 901 | 3,444 |

D saved **40.20% overall** and 70.36% on the edited sweep, winning all six pairs on both measures. The first pair of replies including preparation saved just 1.24%. Peak reader RSS rose 0.73% by paired median. The fresh B process still parsed 322 candidate imports across five questions, with 894 hits and 298 retained records occupying 49,328 bytes of payload in the first pair. Keep the restart cost visible.

The two arms matched on all 360 timed replies. Both preserved the two missing workspace uses and partial coverage. In separate public controls, same-source importers followed different destinations across linked roots after switching a forwarding statement and reverting. Alias, escaped name, type-only import, broken syntax, recovery and disabled-cache cases matched the release. The disabled sessions admitted nothing. Repeat the [untracked file and branch sequence](#can-a-private-checkout-hide-a-new-use) against the release. Local span reuse did not hide the added consumer.

### Does the faster session change the preparation decision?

Yes for further testing. Repeat the preceding six three-arm orders with D as the baseline, then add the session table to both private alternatives. The same two-slot snapshot shares exclusions only. Each session still builds its own forwarding table. Keep the 15% and 50 ms total margin, five wins and the same first-answer and reader memory limits.

| Arm with session spans | Preparation | Both first replies including setup | Edited sweep | Restarted B first reply | Total | Paired savings vs D |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| D alone | 494 | 1,488 | 368 | 899 | 3,505 | — |
| Publish after response | 491 | 1,484 | 366 | 324 | 2,795 | 20.23% |
| Collect during preparation | 622 | 984 | 369 | 324 | 2,317 | 33.36% |

Collecting during preparation now saved **17.72% and 489 ms** over post-response sharing, with six wins. The absolute advantage now clears the relative threshold because repeated work is cheaper. It also cost 127 ms more median setup than D and increased paired peak writer RSS by 10.42%. Paired reader RSS fell 0.21% versus D. Final allocated cache space rose from 484 to 560 KiB. All 540 timed replies matched the earlier public sequence. The damage check initially rejected an extra empty-session diagnostic. After accounting for that line the unchanged binary passed the damage and branch controls.

Keep persistent publication experimental. This history includes a restart and an empty declaration store. It does not cover key ownership, warm backfill, automatic reclamation or other projects. The [earlier deferral](#should-explicit-preparation-collect-import-facts-for-both-agents) still applies to the shipping baseline. Measure the combined design again after reviewing and replaying the session change.

Private Intel Mac SHA-256 digests were `42240c79ee509187454bb15bf7753b41f45998c732576d1a71a9ffc0006aa218` for D and `df429dc54785eba2f621dc7236602bcb3d07a34399d538557f3f742f9a479bba` for the combined binary.
