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
