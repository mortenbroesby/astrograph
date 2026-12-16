# Should concurrent impact queries share a coordinator?

**Keep independent startup and session-local reuse.** On Frontend Lab, an immutable file saved 29% on six agents restarting together. Including the first wave brought savings down to 13%. A coordinator in the test driver saved 12% overall, even before paying for a standalone service. Neither passed the 15% requirement at both group sizes. Reject waiting on other agents and defer a daemon. The [staggered arrival trial](compact-relationships.md#can-new-agents-inherit-the-first-agents-work) answers a different question because the seed can already exist when followers arrive.

## Workload and accounting

Private release experiments on Astrograph `b1f86d4f`, four logical CPUs on an Intel Mac. Verify the [Frontend Lab](../../comparisons/jcodemunch/frontend-lab.md) export and three clean linked roots at tree `48cf57078af22a87803f92059ccc4e4478211380`. Start one or two stdio MCP clients per root at a barrier. Each asks `find_call_impact` for `demos/canvas-tv/navigation.ts::playbackHint#function` at depth one, then exits. All clients started before the first reply. Restart the entire group with fresh homes and only the experimental transfer state retained. Destroy that state after the second wave.

Charge setup, initialization, checking replies, publication, exit and cleanup to elapsed time. First means earliest delivery from group dispatch. CPU sums driver and children. Compare raw replies to ordinary clients on each checkout, decoded results to the frozen answer on clean inputs, and endpoint bytes and lines to current source. All 324 queue and 576 batch replies had SHA-256 `d17ce339b7beaab41b38b239aaeb23048e0cf1968c14178915630c29c6f99090`. This checks equivalence on one question. It cannot establish complete recall.

A uses the merged implementation. Other arms share only valid compact scheduling records keyed by dialect and BLAKE3 of current bytes within one build. Clients still resolve paths and verify evidence locally. Each group has a private temporary directory. The simulated coordinators run in a Python thread in the driver over a Unix socket. The 1 MiB transfer and 1,024 record limits bound payloads. Checksums catch accidental damage. A trusted peer could still forge omissions or spans.

Tables show median paired savings against A within each block, with positive values favoring reuse. Total covers both waves. Wins count faster totals. Require at least 15% and 20 ms saved with the specified wins at **each** size, at most 10% first response regression and 25% median peak child RSS growth. No child exceeded 512 MiB or its 30 s watchdog. Median paired RSS growth stayed below 1% against A. Driver high-water marks were about 29 MiB across arms and include earlier allocations.

## Per-file requests

B uses ready records and parses misses immediately. C also lets followers wait a nominal 2 ms for in-flight work. Both offer fresh results during the query. A failed exchange disables reuse. Successful exchanges including codec time count toward an 80 ms cutoff checked before another probe. Socket I/O timeouts are 40 ms. Neither limit bounds the whole request.

Run ABC, BCA, CAB, CBA, BAC, ACB, alternating which group size runs first. Require five wins in six for both cold and total. Ordinary median totals were 3.367 and 6.224 seconds.

| Agents | Arm | First | Cold | Restart | Total | Total ms saved | Wins | CPU |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 3 | B | 3.15% | 4.44% | 30.47% | 17.54% | 588 | 6 | 15.41% |
| 3 | C | 3.62% | 3.80% | 21.91% | 12.75% | 419 | 6 | 14.51% |
| 6 | B | 2.58% | −0.07% | 23.85% | 13.27% | 795 | 5 | 11.44% |
| 6 | C | −1.84% | −1.96% | 11.23% | 5.36% | 320 | 5 | 7.07% |

Against B directly, C cost 4.00% and 9.13% overall and lost every restart. Cold remote hits fell from 1,415 to 1,150 of 5,886 opportunities at three agents and from 1,898 to 1,629 of 11,772 at six. All 36 six-agent cold clients in each variant accumulated at least 80 ms. Publication counts miss local parsing after cutoff. Fewer duplicate writes alone would overstate avoided work.

## One transfer after delivery

D reads a file once on first syntax access. After successful response flush a publisher tries a nonblocking lock, syncs a temporary file and renames it into place if absent. E uses the same payload with a single publisher admitted by the in-memory coordinator. Both keep the first snapshot immutable. Every cold client started without inherited records. Each of 32 D/E groups produced one 197,833-byte seed and every restarted client reused all 327 records.

Run ABED, BDAE, DEBA, EADB and the reverse sequence of blocks, alternating group sizes. Require seven wins in eight for both restart and total, with at most 10% cold regression. E must also pass against D. Ordinary median totals were 3.437 and 6.451 seconds. Keep this repeat of B separate from the first series.

| Agents | Arm | First | Cold | Restart | Total | Total ms saved | Wins | CPU |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 3 | B | 1.46% | 1.62% | 24.45% | 15.09% | 501 | 8 | 14.90% |
| 3 | D | −2.68% | −2.69% | 23.69% | 11.63% | 408 | 6 | 13.02% |
| 3 | E | −0.16% | 0.99% | 27.15% | 17.07% | 589 | 8 | 15.73% |
| 6 | B | 9.05% | 6.74% | 15.97% | 9.83% | 635 | 7 | 10.19% |
| 6 | D | 0.36% | 0.58% | 28.87% | 13.22% | 846 | 8 | 14.58% |
| 6 | E | 0.90% | 1.88% | 26.92% | 11.77% | 764 | 8 | 13.38% |

D first showed positive median savings at wave two with three agents and wave one with six. E was positive from wave one at both sizes. All restart rows won eight times. Compared directly with D, E saved 5.05% overall at three and cost 0.79% at six. The [four-round follow-up](#should-agents-keep-their-mcp-sessions-open) also includes agents that stay connected.

## Failure and isolation checks

- At both sizes C, D and E matched fresh controls through same-length import redirection with restored timestamps, checkout switches, malformed syntax and return to base. The redirected tree reported partial coverage with no callers. Across 90 D/E replies the changed clients reused 326 records, untouched clients reused 327 and the seed stayed byte-identical.
- C also handled equal edits in two roots, damaged replies, disconnects, a 16-record cap, disabled caching and a fresh coordinator. Idle driver CPU was below 0.1 ms over each five-second sample. This excludes standalone service launch and supervision.
- Killing a producer on probe 50 left 49 ready records. Surviving replies matched. The initial six-agent check failed to establish all 327 records including the abandoned key after one follow-up. The diagnostic rerun reached that state at both sizes by the first follow-up. Keep bounded recovery open.
- D skipped a held lock and ignored a partial file. E recovered from an interrupted upload. Both fell back locally for truncated, checksum-damaged and over-limit seeds. Damaged seeds remained in place. Disabling caching suppressed transfer traces. Closing the output pipe before delivery produced a broken pipe and zero published bytes for both.
- These trials cover ephemeral state only. Explicit preparation, CLI exit, reset races, fairness, durable recovery, maintenance, pruning and untrusted input validation remain open. Keep the .NET and held-out gates in [the delivery plan](../../openspec/changes/index-verified-relationships/tasks.md).

## Should agents keep their MCP sessions open?

**Yes, when the same agents continue working.** Across four rounds of edits and restarts, the existing session cache beat the private snapshot in 11 of 12 paired histories. Where restarts are unavoidable, the file becomes worth investigating over a longer lifetime. The two-wave comparison above still stands.

At `b5e4965c` use the same production and prototype binaries, roots, question, fresh controls and resource limits. A restarts all ordinary clients each round. D restarts them with one immutable file as above. P keeps each ordinary MCP client alive, bound to its original checkout. Start each round at a barrier. Record cumulative wall time through the following steps.

1. Query three clean checkouts.
2. Redirect the import in one checkout from `./navigation` to `./navigatiox`, preserving size and modification time. Query all three.
3. Apply the same edit in a second checkout. Query all three again.
4. Revert both edits, query again, close all processes and dispose of the temporary state.

Include writes, verification and setup. Intermediate measurements leave retained resources open and exclude later shutdown. There is no developer think time. Run ADP, DPA, PAD, PDA, DAP, APD, alternating group sizes. Require five of six wins, at least 15% and 20 ms paired median total savings at both sizes, at most 10% regression on earliest delivery and first round and at most 25% growth in peak child RSS. Compare D against P separately before preferring a snapshot for continuing agents.

| Agents | Arm | Through 1 | Through 2 | Through 3 | Total savings | Total ms saved | CPU savings | Peak child RSS growth |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 3 | D | 3.15% | 16.03% | 19.80% | 20.76% | 1,378 | 20.74% | 1.06% |
| 3 | P | −0.36% | 15.70% | 20.43% | 23.17% | 1,529 | 23.87% | 5.26% |
| 6 | D | −0.26% | 13.66% | 17.90% | 20.12% | 2,453 | 20.43% | 0.98% |
| 6 | P | −0.57% | 16.02% | 21.37% | 23.88% | 2,938 | 24.37% | 4.19% |

All percentages are medians of paired changes against A. Its median totals were 6.760 and 12.193 seconds. D and P both won all six comparisons from round two onward at each size. P crossed the savings threshold at round two for both sizes. D needed round three for six agents. Earliest delivery regressed by at most 2.68% on paired medians. Against P directly, D took 4.31% longer at three and 4.95% longer at six. This compares whole lifetimes, including process startup and shutdown. It cannot isolate the cost of reading a snapshot.

All 648 timed replies matched the corresponding fresh control. The redirected checkout returned partial coverage with no callers. D reused 326 records and added one locally on every edited restart, including the identical edit in the second checkout. The seed stayed at 327 records. Clean and reverted readers reused all 327. Sharing private edits would need a separate test.

For 72 separate D and P replies, we added two untracked copies of `index.tsx` to one worktree, one beside the target and one in a subdirectory with its own byte-identical `navigation.ts`. Only the adjacent copy added a caller to the original target. Deleting that copy removed its caller while the other copy remained. Removing the subdirectory's files restored the original reply. Siblings stayed unchanged.

Keep session reuse. A snapshot is still experimental. This history covers one partial JS/TS question, a trusted temporary directory and a single generation. It does not qualify durable sharing, idle memory cost, cleanup, .NET or the held-out workload.

## Private evidence identities

SHA-256 values identify the original local artifacts. The experimental binaries and raw traces are outside the repository.

| Artifact | SHA-256 |
|---|---|
| A | `b355bc8da19f2dcd9691c3e82a023ea7a393de94f6e8e56f43179e079377955c` |
| B/C | `00056955122b0946885d482de3fddbdb156a96679f92556ec6c6a415f01f4437` |
| D/E | `931418b67807644b95e844eef1c4a439a461aa9c0251c0e252b3aea52acd7cfd` |
| Queue plan | `b3388c3c530abae2a9a32c9ea6c4cab8273d4e70986981e2eb46f330961ce340` |
| Queue trials | `32348cbf0226fd5dea03f39486ae741225a0aa40555acb109441be4ca415e7a0` |
| Batch plan | `1645ea7da3448613871bde4769b65b62f917ffa2b41283875ca8264f180eb476` |
| Batch trials | `dc1a7e7691b0aba465198a4a6cdd3c531fba715a7c8cc583fab75562105b2a17` |
| Four-round plan | `039bf7430830cb6605fc5ccf36a611099f7a1ef83b44fe3fa660b9f53166ad38` |
| Four-round trials | `58e464f7e47a56466408401c6f534393c59672cda52d68f64b91e56d9bd49fff` |
| Duplicate path controls | `171243cdcc52addc69ab6ac74dbc27394d89a8adf1352dcb05eff8f081ab3584` |

## Does losing a producer strand the other worktrees?

**Reject per-file coordination for this workload.** The specific record held by the dead producer recovered in all 18 histories. At six agents the shared set was still incomplete after the first two waves in every history. Even a complete set could fail to reach the clients.

### Separate ownership from transport

At `c0ea787e` rebuild the private queue client with the same per-file protocol C. Use the [same Frontend Lab question and three clean linked roots](#workload-and-accounting). Compare each surviving client's raw answer to the ordinary merged release on that checkout and reopen every endpoint. Build a serial reference by querying all three roots. It contains 327 distinct keys and 207,937 bytes of payload. At every observation, drain closed connections for at most three seconds, check for stranded requests and compare every retained key and payload against that reference.

Start a producer on the first checkout. Stop it at lookup 50 after verifying that 49 records are ready. Send its miss response while the process remains suspended and owns the reservation. Require termination by SIGKILL without a delivered answer. Test three orders in three rotating blocks at each group size.

- **Before** kills the producer before launching a full replacement wave.
- **During** kills it when the first competing request arrives for the reserved key.
- **After** keeps it stopped until all other agents have answered. A follower published the reserved key before termination in all six such histories.

During and after use two or five followers. Start on checkouts two and three, then cycle through one, two and three for the five-follower case. After this first wave start two further full groups, then two individual clients. Use fresh processes and homes throughout. Preserve the same coordinator within a history. Require all 327 records after wave one and all clients to reuse all 327 in wave two. A full store and a complete transfer are separate observations.

| Agents | Full store after wave 1 | After wave 2 | After wave 3 | After first lone client | Complete transfers in wave 2 |
|---|---:|---:|---:|---:|---:|
| 3 | 5/9 | 9/9 | 9/9 | 9/9 | 15/27 |
| 6 | 0/9 | 0/9 | 2/9 | 9/9 | 0/54 |

At six agents the first wave left 116–196 records. All 48 surviving first-wave clients reported at least 80 ms of cumulative transfer time. The client checks this allowance before another lookup, so an individual transfer can take it past the limit. The second lone client reused the entire set in every history. All 267 surviving answers matched. No dead producer retained a reservation after disconnection.

### Can a complete store still miss?

Remove the producer entirely. Preload a fresh coordinator with the first 49 entries from the ordered serial reference or with all 327. Repeat three blocks per size and seed. Run two full waves with new processes and then one lone client. With 49 records, six-agent groups left 136–149 after the first wave and 196–280 after the second. A lone client completed each set. With all 327 available from the outset, three-agent clients reused all records on 18/18 group requests. Six-agent clients achieved that on only 8/36. The other 28 reported at least 80 ms of transfer time. All 120 answers still matched. A crash is unnecessary to reproduce the loss of reuse.

Pack the identical records into one sorted, checksummed transfer and repeat those controls through a Unix socket and a file. The compact batches used 33,064 bytes for 49 records and 197,833 bytes for 327. Both arms inherited exactly the available records on every request. All 240 replies matched. This separates the benefit of transferring a batch from the choice of transport. It does not show a speed advantage or justify a service. With only 49 available, every restart still added the same 278 records locally and left the seed unchanged.

| Private recovery evidence | SHA-256 |
|---|---|
| Merged release | `74b551f09eb5c81ea6a12ce561f86e8a8dc0d473f985aa33fcb23ad10e1c0105` |
| Per-file client | `b71fe2d07c425f485ff6fb4ad78d24ce67d4485f5b598977d3ceb25d799eb106` |
| Batch client | `2fa0bc5291d545b39926949b412b1c54a60e350c5ad21c2d0f70a00197ef1e87` |
| Interrupted histories | `a0905ed39944d7f1aabb531c616b19cc977a496723b4f210a79465bd03a0e7a7` |
| Per-file controls | `ee288202e0a4ff86e51ae3a6914937e8914c7252923f551c5688e5f0d54bedc0` |
| Batch controls | `0eb9ca8032cfa02f1c19814a295fa3673c9df2d8ddac917e1224d81940baf84a` |

## Can new sessions recover what the base lacks?

Keep the starting file immutable. In a private Rust build, load additional scheduling facts from a second file bound to the BLAKE3 digest of the starting batch. Key individual records by dialect and current source hash. Each checkout still determines membership, import destinations and proof locally. This models one part of the [worktree design](../../comparisons/worktree-indexing.md#candidate-local-design-and-rejection-criteria). The harness chooses the files. There is no product cache, durable worktree pointer or verified registration protocol in this experiment.

After successful delivery, skip publication if the session has no new keys. Otherwise try a nonblocking file lock, reread the current additions, merge by key, sync a temporary file and rename it. Reject an output over 1 MiB or 1,024 entries. Losing the lock drops that publication. The independent starting and additional files each have limits. This supplies no bound across all worktrees or old versions.

### What should be private?

Start with the same 49 records, then use six waves of fresh agents. Read the original, restart, redirect the import in checkout two, apply the identical redirect in checkout three, revert both and repeat. Restore modification times after each same-size edit. Keep the first checkout clean. Check against ordinary answers and current endpoint bytes at three and six agents. The redirected importer must lose its caller and report partial coverage.

| Policy | First restart hits per agent | Hits on first redirect by that checkout | Hits when another checkout repeats the edit | Extra bytes retained after revert |
|---|---:|---:|---:|---:|
| Immutable seed alone | 49 | 49 | 49 | 0 |
| Additional file per checkout | 327 | 326 | 326 | 498,590 |
| Shared additional file | 327 | 326 | 327 | 166,878 |

All 162 replies matched. The starting 33,064 bytes stayed unchanged. The private additions ended at 164,834, 166,878 and 166,878 bytes. The shared file saved one extraction per new client on the repeated edit. Both policies with additions reused 327 records after revert. A content key can survive the change even when its old caller result is no longer valid.

### Challenge the shared file

At each size, hold the writer lock. Every agent used 49 records and still returned the correct answer. Then suspend publication with a FIFO in place of the temporary file. After receiving a correct answer, read 512 bytes and confirm the worker holds the lock. Kill the worker, verify the lock releases and leave those bytes in a regular temporary file. A fresh wave rebuilt the 278 additions. The next wave inherited all 327 records per client.

Truncation and removal each triggered reconstruction of the same additional bytes. Switching the base to 48 entries refused the earlier additions. Restoring the original base recovered the original file. Simultaneous distinct redirects in the second and third checkouts added both keys in the observed wave. The next two waves and the revert reused 327 records per client. These cases do not prove fairness, safety against forged syntax or recovery after a machine crash. A trusted temporary directory and cooperative processes are assumptions.

### How much missing work justifies another file?

Use the same private release for both modes. Within each pair, start with the same pre-encoded seed. Enable or omit the shared additional file. Compare the 49-entry and 327-entry cases separately. Charge directory setup, writing the seed, all six waves, edits, raw comparison, endpoint checks, publication, shutdown and disposal. Exclude creating linked checkouts, generating starting records and acquiring independent answers. This measures the cost of **returning to an existing base**. It cannot establish the break-even point for constructing one.

A and B start with 49 entries, C and D with 327. B and D enable additions. Run ABCD, DCBA, BADC, CDAB, ACBD and DBCA with alternating group sizes. Keep all six paired observations per comparison. Apply the 15%, 20 ms and five-win thresholds to the incomplete case. Guard the complete case against more than 10% median paired elapsed regression. For both, allow at most 10% regression to earliest delivery and first wave completion, and 25% growth in peak child RSS. Bound clients at 30 seconds and 512 MiB each. Positive percentages below mean savings, including for CPU (driver and children). Times are arm medians. Differences are medians of paired observations.

| Initial records | Agents | Seed only, s | With additions, s | Total savings | Paired ms saved | Wins | CPU savings | Peak RSS growth |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 49 | 3 | 9.715 | 7.992 | 17.51% | 1,706 | 6/6 | 17.77% | 1.49% |
| 49 | 6 | 17.991 | 14.398 | 20.72% | 3,734 | 6/6 | 18.87% | 1.57% |
| 327 | 3 | 7.609 | 7.591 | 0.61% | 39 | 3/6 | −0.01% | −0.07% |
| 327 | 6 | 13.822 | 13.790 | 1.31% | 186 | 5/6 | 0.16% | 0.25% |

All 1,296 replies matched their controls. The largest paired median regressions were 0.13% or less for earliest delivery and 0.91% or less for the first wave. The first request on a complete seed had no additional data to inherit, so avoid attributing variation there to reuse. Both starting states ended at 199,942 total file bytes with additions enabled. From 49 entries each history published 331,712 bytes across two replacements. Starting complete required only one 2,109-byte addition. Unchanged restarts and reverts published nothing. Publication bytes measure serialized writes, excluding filesystem overhead. The functional checks compared seed bytes directly. Timed runs retained final file sizes and publication counters, without saving a final seed digest.

**Keep batched recovery as a candidate for incomplete bases.** The extra file passed the incomplete-base threshold at both group sizes. A complete base plus one repeated edit yielded little additional benefit. The experiment does not justify writing a shared file for each edit or enabling production storage. Keep the existing session cache. Before extending the design, compare the cost of creating a complete base with incremental repair, include repeated changes and reclamation, and apply the [R5 gate](../../engineering/backlog/174.md#retrieval-roadmap). This one partial Frontend Lab question supplies no .NET or held-out result.

| Private evidence | SHA-256 |
|---|---|
| Rust release with optional additions | `51402a05f145afbfbd101f5263ee4034ddf1017b94a580cae968699c5b1ab56a` |
| Checkout comparison | `63797b8a459eb128502b62a77eaa1acbce5993a663f87e78e8cbef8e5a1c9a4b` |
| Failure controls | `020d6c501d334d9e09cadc8093faa6dd63416d650f2234c146bc2d3b02996ad9` |
| Timing plan | `d592b88282bae38b92d21b004c930febd7252019e33d14726adcbe036463091a` |
| Timed histories | `eada47ee80610b92f4a3c485e4f9218b9bef6d37c10d7e7ceca477fbd0893962` |

## What if agents pay to build and retire snapshots?

The [additional-file trial](#how-much-missing-work-justifies-another-file) started from encoded data. At `2612681b` start empty. Compare up-front preparation with publication after an answer on the same linked Frontend Lab roots and impact question. Use the same ordinary release as the recovery trial. Keep the experiment in a private directory on one Intel Mac.

### What gets stored?

The private Rust build stores compact scheduling records keyed by dialect and source hash. It discovers current files and verifies source in each checkout. An experimental preparation command runs the bounded syntax pass directly, without resolving a target or producing a caller answer. The other publication path runs only after a response flush. Both write a sorted, checksummed file through a temporary file, sync and rename. The first successful publisher for a version wins. Each file contains only records used in that pass. No path, answer or binding proof is inherited.

An absent version can read its predecessor under a shared lock. Publication copies the required records into a self-contained snapshot. Retiring a parent cannot invalidate an existing child. The tradeoff is repeated storage of unchanged syntax. The harness selects among eight fixed version names and supplies a predecessor and a fake day. These names do not establish repository identity, checkout generation, compatibility across builds or live membership.

### How are readers protected?

Each session keeps its own shared lock on the selected version. A nonblocking writer lock serializes publication, demand updates and cleanup. After three snapshots accumulate, try to return to two. At hard capacity, attempt to reclaim one before admitting a fourth. On close, release the reader lock and try one cleanup pass. Prefer the least recently used eligible version, breaking ties by version number. Require an exclusive pin and at least two days since recorded demand. Advance the clock monotonically. Age alone never starts eviction.

Limit the record table to 1,024 entries and 1 MiB of variable data, individual records to 64 KiB and each serialized snapshot to 256 KiB. Three ready files and one scratch file allow at most 1 MiB of serialized snapshots in this fixture. Metadata, allocation granularity and transient encoding memory are separate. A failed lock attempt permits live answers and may drop a write. The prototype reports publication, deferral and eviction to the driver.

### Can a quiet session return safely?

- Open six clients in pairs across three versions. Stop one owner, advance to day 32 and request another version. The write deferred. Killing that owner left the other pin intact. Closing the remaining owner made the original snapshot reclaimable and allowed a later write.
- In the first build, a reader used its snapshot again on day 32. Only the first delivery had updated demand. Closing the second reader of that version immediately evicted it. After updating demand on each delivered impact scan, the returning pair kept the snapshot through day 33. A fourth write deferred. Closing the other old pair reclaimed their version and the write succeeded on retry.
- At capacity, a clock rollback and a one-day advance both preserved the three snapshots. On the second day cleanup could reclaim space. With two snapshots, advancing from day 5 to 45 left both intact.
- Stop a publisher after writing its temporary file. Another client still answered correctly and skipped publication. Kill the writer. The next enabled writer removed the abandoned scratch file and published successfully. Disabled caching produced no files.

The first driver tried to inspect a temporary timestamp during rename. The corrected driver waits for a publication trace before inspecting open clients. At three protected snapshots the revised control observed 593,542 logical bytes and 622,592 allocated bytes. After the last pin on the first version closed, those figures fell to 395,708 and 421,888. These are sampled file sizes and allocated blocks, excluding directory overhead.

### What does a complete history cost?

Use three agents, one per checkout, then six, two per checkout. Start with empty stores and private homes. Synchronize clients before each request and require all to start before the earliest reply. Compare four strategies.

| Arm | Process lifetime and preparation |
| --- | --- |
| L | Restart the ordinary release for every query. |
| P | Keep one ordinary MCP process per agent through six queries. |
| U | Prepare on the first checkout before each new version. Restart each client for every query. |
| F | Restart each client for every query. Allow publication after delivery without waiting for a preparation command. |

Start clean. In the second checkout redirect the relative import in `demos/canvas-tv/index.tsx` from `./navigation` to `./navigatiox`, preserving size and modification time. Propagate that edit to the other two checkouts. Revert the first, then the remaining two. Repeat unchanged. Assign versions 0, 1 and 2 to successive pairs of waves on days 0, 3 and 6. Each version starts with three identical checkouts. The previous version is the only parent candidate, even on revert.

Run all four arms in each block, alternating which agent count starts. Keep all six orders (LPUF, FUPL, UFLP, PLFU, FLPU, UPLF). Charge temporary storage setup, edits, preparation, foreground work, reply and endpoint checks, publication, shutdown, storage sampling and disposal. Exclude fixture creation, independent control acquisition and final scoring. Measure CPU across the driver and its children and maximum RSS for any single child.

Require byte equality with current controls, versions 1 and 2 remaining, operations within 30 seconds, child RSS below 512 MiB and paired median peak RSS growth at most 25%. At each size require paired median total savings of at least 15% and 20 ms with five wins in six. For a default, also limit paired median regressions in earliest reply and first complete wave to 10% each. Compare restart strategies against L and separately against P.

### Which costs amortize?

All 1,296 replies in 48 histories matched their controls, including the distinction between clean and edited answers. Every U and F history wrote 593,494 bytes across three snapshots, evicted version 0 once and finished with versions 1 and 2. Between waves the largest sampled store was 395,692 logical bytes and 417,792 allocated bytes. The protected-reader control above shows why these samples understate peak occupancy.

Times below are medians in seconds. Savings are medians of paired differences or percentages against L. Positive values mean less time. The first reply includes any preparation before launch.

| Agents | Arm | Total | First reply | Total saved | First reply saved | First wave saved | CPU saved |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | L | 10.255 | 1.590 | — | — | — | — |
| 3 | P | 7.575 | 1.649 | 25.52% | 0.17% | −0.03% | 26.02% |
| 3 | U | 8.013 | 1.570 | 21.49% | −1.32% | −0.89% | 25.68% |
| 3 | F | 8.087 | 1.671 | 21.72% | −3.34% | −2.52% | 21.82% |
| 6 | L | 18.849 | 3.037 | — | — | — | — |
| 6 | P | 13.590 | 2.999 | 28.64% | 0.13% | 0.14% | 27.53% |
| 6 | U | 14.488 | 2.596 | 23.00% | 12.79% | 12.71% | 26.90% |
| 6 | F | 14.624 | 3.021 | 23.40% | −0.71% | −1.15% | 22.84% |

Both snapshot strategies beat L in all six pairs at each size. U saved 2,193 and 4,355 ms at three and six agents respectively. F saved 2,238 and 4,427 ms. Both reached 15% cumulative median savings by wave three at three agents and wave two at six. Peak child RSS stayed below 20 MiB and paired median growth against L stayed below 1.5% for both. The three preparation commands together cost 626 and 639 ms. U beat F on total time in only three and two pairs, despite delivering the first six-agent answer 12.60% sooner by paired median.

**Keep continuing sessions where possible.** P won every total-time pair against both snapshot strategies. U took 6.32% and 7.32% longer than P, F took 6.71% and 6.97% longer. Keep batched snapshots as a candidate for agents that must restart. These results establish no general requirement to prepare first.

### Why revise the lifecycle?

- **Revert missed reusable work.** At the start of version 2 every F client reused 326 of 327 records. Version 0 still held the original syntax, but clients consulted only version 1. U moved that work into preparation. Test content-based selection across retained versions, charging discovery and validation, before claiming reuse on revert.
- **A busy writer erased the grace period.** U logged 5 and 42 deferred publication attempts, F logged 12 and 55, across the three- and six-agent blocks respectively. A deferred attempt can skip a demand update even when the file already exists. In a separate control, read version 0 on day 32, close it and publish version 2. Version 0 survived when the read recorded demand. Holding the writer lock during the same read let the next pressure pass evict version 0 immediately after release. Active pins worked, recent use after close remains unreliable.
- **Damage blocked refill.** Two reads of a truncated snapshot returned correct answers with zero inherited records. The 70-byte file remained. Copying valid bytes under the wrong version also yielded zero hits. Publication skipped both existing destinations. Removing the mismatched file allowed automatic refill and 327 hits on the following request. A broken response pipe published no snapshot. Unavailable storage still allowed a current answer.

Reject this cleanup policy for production. Require reliable demand recording or conservative deferral during contention and automatic repair that respects other readers. The checksum detects accidental damage only. These trusted-directory tests cover one partial Frontend Lab question and synthetic version transitions. Keep generation ownership, reset, wider language coverage, the .NET comparison and held-out qualification open.

| Private artifact | SHA-256 |
| --- | --- |
| First delivery-only controls | `631d147c51dda7698ce23625fce34d18bc86b147a44e36a3eeb8f2c49b7d998f` |
| Revised controls | `3ca967cc92a0c5528ba83eb636077b8607eeea43754d271e722cb06296d09a94` |
| Revised executable | `fb269cb54dc38469f34e8c24ee9c14b7e8781eb081f07d708da59bd3c9507685` |
| Timing plan | `4d8fdd55fdd69262f02b188e55a0adfb42c57657ba2766dbfc7a946869c3870c` |
| Histories | `aa14a28548c7adf173b8190592fd8eb5a056716b1fd5151fc771817d287e088e` |
| Damage and contention controls | `6ce19878f23b34d32546e551a3418d03e5b9834334de80b79826a28599ef87f1` |

## Which snapshot should a returning worktree use?

The [lifecycle experiment](#why-revise-the-lifecycle) rebuilt an unchanged file on revert. Test three selection rules in one private release at `49c39d0c`. Keep the same Frontend Lab tree, three linked roots, impact question, per-client temporary homes, record limits and pressure policy. Only source bytes and dialect establish a syntax hit. Each checkout discovers its own files and verifies its own evidence.

| Rule | Starting snapshot when version 2 is absent | On missing content |
| --- | --- | --- |
| P | Immediate predecessor, version 1 | Parse locally. |
| H | Same as P | Once per process, try each other retained snapshot by ascending version under a shared pin. Add distinct records within the session limits without displacing existing entries. |
| G | Run `git rev-parse HEAD` in each root and consult a prepared commit-to-version map. Fall back to P for an unknown commit. | Parse locally. |

### Can a commit predict local edits?

Prepare version 0 from the original tree on day 0. On day 3 prepare version 1 from a private commit redirecting `./navigation` to `./navigatiox`. On day 6, put the first two roots at the original commit. Apply the redirect only to the second, preserving size and modification time. Put the third at the edited commit and restore the original importer without moving HEAD. The first and third must give the same answer and the second must lose its caller.

| Rule | Original | Original with redirect | Edited with local revert |
| --- | ---: | ---: | ---: |
| P | 326 | 327 | 326 |
| H | 327 | 327 | 327 |
| G | 327 | 326 | 326 |

These are reused records per client out of 327, with two clients per checkout. All replies matched current controls. G selected the wrong variant for four clients. Checking current bytes preserved the answer. H recovered both variants while both snapshots existed.

On clean roots, six H clients each reused all 327 records with version 1 missing or truncated. Truncating version 0 instead left 326 hits. Removing both left zero. A reader pin on version 0 kept it alive through publication and pressure retired version 1 instead. No damaged snapshot contributed records.

### How much time does selection save?

Compare a clean return to the original commit after the one-import change and after a synthetic broad change. The latter also appends a newline to each tracked JS, JSX, TS and TSX file. Copy the two ready snapshots into a fresh store before each wave. Alternate three and six agents first across six blocks (PHG, GHP, HGP, PGH, GPH, HPG).

Measure from dispatch through selection, client startup, response checks, publication, shutdown, pressure and file sampling. Exclude fixture construction, checkout, map construction, initial preparation, ordinary control acquisition and test teardown. Charge the Git subprocess to elapsed time. RSS measures the largest Astrograph child. Compare against P with paired median savings of at least 15% and 20 ms, five wins in six, earliest response regression at most 10% and RSS growth at most 25%. Require both sizes on both workloads for general adoption.

All 324 timed replies matched. Peak RSS stayed below 20 MiB and individual MCP operations below four seconds. Version 0 retired and versions 1 and 2 remained in all 72 waves. Preparing the original and changed snapshots once took 423 and 99 ms for the narrow fixture and 413 and 383 ms for the broad one. These setup observations are outside the paired comparison.

| Revert | Agents | Median wave ms P / H / G | H savings vs P | H wins | G savings vs P | G wins |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| One import | 3 | 1,303 / 1,316 / 1,377 | 1.87% (24 ms) | 4/6 | −2.61% (−34 ms) | 2/6 |
| One import | 6 | 2,242 / 2,241 / 2,645 | 0.13% (3 ms) | 4/6 | −15.36% (−367 ms) | 0/6 |
| 324 files | 3 | 1,790 / 1,331 / 1,339 | 25.30% (451 ms) | 6/6 | 26.13% (463 ms) | 6/6 |
| 324 files | 6 | 3,044 / 2,347 / 2,345 | 20.41% (602 ms) | 6/6 | 23.50% (710 ms) | 6/6 |

Savings are medians of paired differences and ratios, so their signs can differ from comparisons of separate medians. P reused 326 records after the narrow edit and 11 after the broad edit. H and G reused all 327 on every clean revert. H read an additional 197,834 bytes per client either way. G spent a median 35–65 ms per client selecting a parent across the four cells. On the narrow six-agent case its earliest reply regressed 14.11%. On the broad case both alternatives improved earliest reply by over 20% at both sizes. Paired median RSS growth against P stayed below 2%.

**Reject a Git subprocess per request and unconditional scanning of history on the first miss as general defaults.** The broad stress case supports exploring content lookup when many records would otherwise need parsing. This trial does not locate a crossover or establish how frequently those changes occur.

### Does the first publisher decide what survives?

Force the original or redirected checkout to publish version 2 first. Keep an active pin on version 0 or leave it unpinned. Compare snapshot payloads excluding checksum and version byte. Run six H clients against the three divergent roots, close any pin, then restart all six.

Version 2 duplicated the first publisher's variant. Without a pin, version 1 survived alongside it. When the redirected checkout published first, four clients each missed the original record in both waves. With the pin, version 0 survived instead. When the original checkout published first, two clients each missed the redirect in both waves. The other two combinations had no misses. Every reply remained current.

In a separate untimed build, let the version 2 publisher finish collecting available records after delivery if H had not already done so. Try encoding the union within the existing 256 KiB output limit. If too large, encode only records used in the current pass. Across all four combinations the resulting file contained exactly the 328 distinct original and edited records, including both variants, in 199,878 bytes. All 48 subsequent requests reused 327 records each. No additional binding or path evidence was stored.

The broad union needed 388,600 bytes in memory before rejection. The 197,834-byte fallback payload matched the original records. Alternating the second root between commits four times gave all 327 hits on 24 requests because both versions remained available separately. This fallback can still lose a variant under different pressure.

### Does merging pay for itself?

The controls above covered 191 untimed replies in addition to the 324 timed selection replies. In a separate comparison, force the redirected publisher to win without a pin. This lost the original record for four of six followers. Compare the original H build (O) with the merge build (M) in six pairs per group size (OM, MO, MO, OM, OM, MO), alternating which size goes first. Start with both snapshots ready. Charge the publisher through exit and two successive waves of fresh mixed-root followers, including validation and pressure. Exclude store copying, priming, independent controls and teardown. Apply the same performance thresholds to these totals.

All 240 additional replies matched. M restored every missing record and increased the published snapshot from 197,826 to 199,878 bytes. At three followers the paired median saving was 0.61% (19.9 ms, four wins). At six it was 0.35% (16.3 ms, three wins). Median publisher time through exit was 844 vs 833 ms at three and 850 vs 847 ms at six (O vs M). Earliest delivery improved by less than 0.5% and paired median peak RSS grew by less than 1% at both sizes.

**Reject automatic merging for this single-edit case.** Preventing repeated parsing did little for elapsed time even when the publication order favored merging. Sustained edits, overflow and safe reclamation across resets remain unqualified. They used trusted directories, two known commits, synthetic version IDs and one partial answer. The Git map supplied by the harness omits the cost of maintaining it. Shared storage still needs the cross-project gate.

| Private artifact | SHA-256 |
| --- | --- |
| Selection plan | `9051a2819fc0534eae3aa8c3aa52dfe8fce734014c062ec50e79ff51439dd2c5` |
| Selection executable | `f70747eb91e055e5b211288a1545fe2f6b8eeeb1262782029e856da58bd451b0` |
| Timing | `6a8f29608e2e22bc9df294a583fff4943380366470def019782fd6fc16bbb1dc` |
| Damage and divergent roots | `6ab1d0ef95e0011307f57c1525871cfd9500cca0a639da2be3bd7e6d562268e9` |
| Forced publication order | `c0eaba6e9235870e09e0c796af9f28582ac1c4ceb774ac5a955b7996ab7fcb31` |
| Merge executable | `7781b6f86319281a332915d104b5325a17c01dc3d9a96fbeac842bbd91e9326b` |
| Merged variants | `7c2ce05dca5abd2057891d26c8ad3014bc5bad90ac444d02338da9330ca28a79` |
| Oversize fallback | `2a779bae7866589196d2e2990bdad54cd6f5c4079da688ce8f1432075276e1f3` |
| Merge timing plan | `d2bcaa011686e3daea033d6470f994c2a4a3118165c5e5425a10244f50ff0087` |
| Merge timing | `80063ea8d5c9b4656030a2458ab7ad6d3e5d0963c45cc551ac947c840f275ad2` |
