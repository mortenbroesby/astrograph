# Prepared discovery and named lookup

**Keep the current lookup.** Reading a checked SQLite record avoided syntax work on prepared files. It also added a checkout generation check, cache open, digest and read on the edited path. The matched latency gate failed even though exact evidence was preserved. Revisit when a lower-overhead path can demonstrate the same eligibility, generation and final byte checks on both hits and misses.

## Reproduce the decision

Use the [agreed sampling and costs](../comparison.md#agreed-limits-and-sampling). The [session baseline](https://github.com/mortenbroesby/astrograph/commit/af383427395ed74cf9841cae6140644b938899ac) and disposable trial both used the locked 2.3.0 release profile, rustc 1.90.0, x86_64 macOS 13.7.8. Build separately. Verify the source path in each depfile. Exclude an initial shared-target run that reused the wrong executable.

For the trial only, at the existing lookup extraction site, use the same declaration index as search. With caching enabled, get repository_inventory::generation(root), open Index::declarations(root, false, scope), then read Declarations under declaration_key(syntax, &source). Extract only on an outer miss. An inner None is invalid syntax. Leave source acquisition, matching and final live-source validation unchanged. Never cache the short-circuit query miss.

In separate counting builds count entry to parser.parse, JS validity traversal, QueryCursor creation or rules.walk, source opens in read_source, content key hashes, SQLite probes and successful checked deserializations. Compare actual returned spans independently. Do not time logging builds.

| Operation | Baseline | Disposable trial |
| --- | --- | --- |
| Cold named TS / C# | Two reads, one parse and one query each. One extra validation walk for TS. | Same before the index exists |
| First preparation | Four reads, hashes, probes and parses. Two queries, one validation, two shared walks. 112 CLI bytes. | Same |
| Prepare again | Four reads, hashes, probes and hits. No parses. 112 bytes. | Same |
| Exact discovery | Six reads, four hashes and hits. No parses. 715 bytes. | Same |
| Prepared named TS / C# | Same work as cold. 375 / 438 CLI bytes. Missing names 76 each. | Two reads, one hash, probe and hit each. No parse, validation or query. Identical bytes. |
| First named lookup after edit | Same work as cold | Cold work plus a digest and failed probe per file |

The four-file Git fixture used CRLF, a UTF-8 comment, two MeasureParcel methods per language (Envelope and Crate in TS, Satchel and Pallet in C#), and unrelated Rust and Zig capacity methods. Change only blå to grå and rød to sød. Match both declarations, including their original indentation and half-open byte ranges. Check TS ownership against outline because the exact result omits the parent. Reject swapped owners, shifted coordinates and stale excerpts.

For each of seven alternating pairs use a fresh product cache. Time complete process output for --version, cold find-declaration, prepare-index twice, declaration search and prepared TS then C# lookup. Start serve, initialize and list tools. Twice request selection search, TS then C# find_declaration and read_selected. Edit both files, reopen the stale selection, repeat each lookup, then repeat CLI preparation and lookup. Record every full frame including errors. Measure elapsed monotonic time through the corresponding reply.

| Median ms | Baseline (range) | Trial (range) | Maximum |
| --- | --- | --- | --- |
| CLI prepared TS | 34.946 (31.348–42.135) | 36.392 (32.071–40.909) | 38.441 |
| MCP initialization | 8.413 (7.980–10.208) | 8.364 (7.200–9.190) | 9.413 |
| Second C# lookup | 1.864 (1.567–2.241) | 2.883 (2.629–3.032) | 2.864 |
| Edited TS | 2.015 (1.800–2.911) | 3.394 (3.007–4.272) | 3.015 |
| Edited C# | 1.803 (1.743–1.926) | 3.296 (2.575–3.434) | 2.803 |

<details>
<summary>Seven paired observations for each failed gate, in milliseconds</summary>

Each cell gives baseline / trial. The trial ran first on even-numbered pairs.

| Pair | Second C# lookup | Edited TS | Edited C# |
| --- | --- | --- | --- |
| 1 | 1.566618 / 2.672123 | 1.800005 / 4.272090 | 1.762573 / 3.295601 |
| 2 | 1.777186 / 2.991571 | 2.171090 / 3.443190 | 1.915355 / 2.575282 |
| 3 | 1.962918 / 2.629019 | 2.911338 / 3.068452 | 1.743318 / 3.404776 |
| 4 | 2.098883 / 2.867780 | 2.014512 / 3.379747 | 1.755833 / 2.816469 |
| 5 | 1.778416 / 2.883355 | 2.030532 / 3.007345 | 1.802545 / 3.180261 |
| 6 | 1.864391 / 2.991952 | 1.873671 / 3.462992 | 1.925674 / 3.434041 |
| 7 | 2.241187 / 3.031635 | 1.950744 / 3.394115 | 1.913894 / 3.329535 |

</details>

## Where the handoff helps

In the [Restart controls](../../../../../benchmarks/frontend-lab/trace-held-out-controls), useFlight in demos/lunar-lander/use-flight.ts covers lines 20–117 and bytes [454,3863). Preparation wrote 328 records and left six unprepared. Scoped declaration search reused one and returned 3,683 CLI bytes. Named CLI lookup returned 3,703 bytes on both builds with the same count reduction. Seven separate server pairs showed median prepared lookup of 6.952 vs 5.293 ms for this 3,864-byte file. This single benefit cannot justify a file-size policy.

At 4,000 result bytes MCP direct search omitted the sole Restart excerpt with explicit truncation. Selections then read_selected delivered current bytes in 427 + 3,836 wire bytes. A known file and name needed only 3,901 bytes in one call. Four small method hits fit in 1,573 direct bytes versus 1,165 + 268 for discovery and one reopened hit. At 320 both searches omitted the hits. Keep both workflows. The exact declaration cache lacks outline kinds and presentation names. Outline still performs its own extraction. No schema expansion or migration is warranted.

## Candidate verification

The 2.4.0 implementation base is [3d1fd337](https://github.com/mortenbroesby/astrograph/commit/3d1fd3370afff2fcff304680db1926e4441b84bc). The release changed Cargo.lock metadata, which contributes to the declaration cache namespace. Start with freshly prepared rows. The only intervening runtime source edits are [#750](https://github.com/mortenbroesby/astrograph/pull/750) in MCP partial-filtered retry handling. The lookup, registered extraction, indexing, current-source checks and outline implementation are unchanged.

The delivered path retains the existing extraction. The public linked-worktree regression prepares both checkouts, exercises CLI and persistent MCP lookup, and checks a same-size, same-mtime edit, stale selection and unchanged sibling against independently constructed UTF-8/CRLF bytes. The selected-source scenario also exercises scan and persistent modes. The separate paired experiment above is the evidence for the decision. This regression does not establish a latency improvement.
