# Compare Tree-sitter use with jCodeMunch

Use the same developer actions to compare the systems. Focus on the boundary between language-specific extraction, indexed results, exact source retrieval, refresh after an edit, and optional relationship evidence.

**Outcome.** [The installed comparison](#current-source-qualification-for-746) exposed a partial search that could claim a complete miss. The fix shipped. [Prepared lookup](stories/prepared-lookup.md) saved work but failed the latency limits. Keep fresh lookup and outline extraction. [Matched build costs](#installed-resource-evidence) passed after coordinating competing builds. The first observations below are historical.

## Published architecture

jCodeMunch documents language-specific extraction into shared symbol records, file-based incremental indexing, and exact symbol source retrieval from cached byte spans. Separate operations return file ranges and bounded context. Its JavaScript, TypeScript and TSX registrations use distinct grammar coverage as applicable. A stored-content hash check verifies the indexed source. Testing live-worktree freshness requires a separate edited-source case and recording whether each tool refreshed. The upstream internal parse and walk counts are unknown unless measured or published for the pinned runtime. [Architecture](https://github.com/jgravelle/jcodemunch-mcp/blob/db5c9e2ab8c831e6b1e776f696bb0379441e57ac/ARCHITECTURE.md#parsing-and-symbol-extraction) · [Retrieval](https://github.com/jgravelle/jcodemunch-mcp/blob/db5c9e2ab8c831e6b1e776f696bb0379441e57ac/SPEC.md#retrieval-semantics) · [Language support](https://github.com/jgravelle/jcodemunch-mcp/blob/db5c9e2ab8c831e6b1e776f696bb0379441e57ac/LANGUAGE_SUPPORT.md)

Astrograph already registers language-specific declaration extraction and keeps original byte evidence. It can reuse indexed declarations and also performs syntax work on verified current source when following relationships. The observed three caller parses for two connections are the first target. Compare request-local reuse and indexed facts using independently implemented changes and the repository clean-room process.

## First observable checks

An original three-file fixture contains a JavaScript export `isPreviewVisible`, a TypeScript module that imports it, and `README.md` documenting `workspace-preview`. On the installed Astrograph 2.1.0 binary, the JS file outline identified the function and checkout-wide symbol search did not. The connected jCodeMunch runtime indexed the JS and TS modules and returned the JavaScript function on symbol search. Astrograph lexical search found the Markdown text with an explicit include, while the subsequent range read rejected the extension. The connected jCodeMunch runtime skipped the Markdown file in its observed configuration, so the subsequent read also had no file to open. These checks identify handoff cases for the epic. They leave version-matched performance, other configurations and post-edit comparison open.

## Evidence required to finish the epic

- Pin both tool versions and fixture revisions. Use the same source and edit with independent expected locations, equivalent response budgets and a recorded refresh policy. Compare the selected identity, exact bytes and coordinates, active destination, ambiguity, coverage and bounded output through each tool's normal entry points.
- Use the original and retargeted Restart cases, an ordinary JS/TS import with a same-name decoy, and a frontend text file. Verify cold, unchanged and edited requests. Repeat the agreed workflow on the .NET milestone's C# solution.
- Count Astrograph reads, parses, full tree walks or reuse where relevant to each proposed improvement. Separate caller parses from destination work and record response bytes. Leave unobserved competitor counts unknown.
- Record each decision in the existing parity inventory. Keep an existing path when verified evidence meets the workflow. Adopt a change only with merged code, a public-entry regression and a demonstrated reduction in repeated work or a newly completed developer action. Defer a change with the missing evidence and a clear revisit condition.
- Close the epic after the frontend and .NET stories ship, the comparison is recorded, and its verified improvements have landed. Broader latency and coding-agent comparisons can follow. Python remains optional.

## Prepared lookup

For [#746](https://github.com/mortenbroesby/astrograph/issues/746), separate the [pre-Oxc-removal control](https://github.com/mortenbroesby/astrograph/commit/ed147c3c39ccc22cccc900103968adeb1392f0b6), [pre-Zig control](https://github.com/mortenbroesby/astrograph/commit/b263393b946c4d527eb58312032ee8bf926a7ee6) and [session baseline](https://github.com/mortenbroesby/astrograph/commit/af383427395ed74cf9841cae6140644b938899ac). Each build uses its own lockfile. Record the immediate implementation base separately if main moves.

The installed jCodeMunch 1.108.501 matches [tag metadata](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/pyproject.toml). Its [retrieval specification](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md) describes symbol discovery followed by cached source retrieval. Its [configuration](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/CONFIGURATION.md) already documents relaxed freshness and Git refresh checks at most once per 30 seconds per repository and process, up to 50 changed files and a two-second wait. Test the effective policy and explicit refresh separately. The [later design](https://github.com/jgravelle/jcodemunch-mcp/blob/236280c975f2d7eb585f153c53f07b5fe4ae814d/ARCHITECTURE.md) and historical trials have separate pins.

### Ownership at the session baseline

| Developer action | Production path and boundary |
| --- | --- |
| Discover or prepare | [CLI](../../../../src/direct_cli.rs) and [MCP](../../../../src/mcp.rs) dispatch declaration search to [declarations::search](../../../../src/declarations.rs). [prepare_index::run](../../../../src/prepare_index.rs) calls prepare_record. Both discover live paths and use [read_source](../../../../src/search.rs) for bounded, canonical UTF-8 bytes. [select_for](../../../../src/declarations/catalogue.rs) applies operation-specific eligibility. |
| Extract | [provider::acquire](../../../../src/declarations/provider.rs) isolates lazy registration failures. [registered::extract](../../../../src/declarations/registered.rs) parses with language-specific validation, then runs query captures or the bounded Zig/Rust walk. [Candidate::checked](../../../../src/declarations/projection.rs) checks original ranges before exact and outline projection. A query-backed miss can skip collection. Never persist that shortcut as complete analysis. |
| Resolve by name | Both adapters call lookup. It extracts again even after a prepared search. Test reading the complete projection through [Index::declaration_key and read](../../../../src/index.rs) using [generation](../../../../src/repository_inventory.rs). Retain syntax failure, eligibility and final byte comparison even for a miss. [declaration_result](../../../../src/response.rs) bounds the serialized adapter result. |
| Browse and reopen | [File and directory outlines](../../../../src/file_outline.rs) need kind and presentation data absent from Declaration. Measure independently. [Selection read](../../../../src/selection.rs) checks current membership and full bytes before slicing. Plain [range reads](../../../../src/source_range.rs) remain independent of extraction. |
| Follow relationships | The adapters dispatch to [module importers](../../../../src/module_importers.rs), [call hierarchy](../../../../src/call_hierarchy.rs), [semantic references](../../../../src/semantic_references.rs) and [change impact](../../../../src/change_impact.rs). A matching name cannot prove an active edge. [Compiler references](../../../../src/compiler_references.rs) separately verify prepared SCIP sources and convert encoded positions. Charge compiler preparation separately. |

Pair preparation, bounded discovery, named lookup and exact reopening on independently labelled original and edited bytes. Count parser calls, validation walks, extraction passes, current reads, key digests and hits separately from uninstrumented latency. Include complete wire requests and replies, tools/list and any recovery calls. Reject a wrong owner, shifted range or stale excerpt before comparing costs. Leave unobserved internals and provider billing unknown. Adopt only with equal evidence, no extra calls and at least one avoided parse and extraction pass per prepared hit. Otherwise retain the original path and record which check failed and when to revisit it.

### Agreed limits and sampling

On 14 December the owner set ceilings against the matched current baseline. Each installed and compressed size may grow by 5%, clean build time and peak RSS by 15% each, and each median latency by the larger of 10% or 1 ms. Report predecessor language costs separately. Keep the same host, pinned toolchain, locked release profile, prepared dependency inputs and workload. Use isolated product caches. Serialize build and timing runs on a quiet host. Alternate baseline and candidate order over three clean builds per side and seven paired workflow repetitions per state. Record raw samples, median and range, CLI launch, MCP handshake, steady calls and first correct current answer separately. Count work in disposable instrumented copies, never in the latency binaries. A failed correctness check excludes the sample from efficiency claims and stays in the results.
## Current source qualification for #746

The [lookup study](stories/prepared-lookup.md) rejected an unconditional read. [#750](https://github.com/mortenbroesby/astrograph/pull/750) fixed the partial-search contradiction it exposed. [Exact-head checks](https://github.com/mortenbroesby/astrograph/actions/runs/49390176428) included both native Macs. Independent verification d4de9a2d3110 matched CatalogApi.cs to the [pinned digest](../2026-12-10-discover-dotnet-csharp-symbols/baseline.json). The squash 3d1fd3370afff2fcff304680db1926e4441b84bc has the identical tree. With networking denied the installed build returned zero misleading hints across 64 responses where 2.3.0 produced 27. All 20 complete empty responses remained identical. The comparison includes both control settings and selection and exact modes at 320 and 4,000 result bytes. Complete coverage with a budget-truncated hit still gives a truncation notice.

### Equivalent questions and different evidence

Compare af383427 (2.3.0), the 2.4.0 product tree at 3d1fd337 and installed jCodeMunch 1.108.501. Use Git checkouts, separate empty product caches, current bytes as the oracle, no AI summaries, local identity and the six advertised comparator tools via order. Use 4,000 bytes per serialized retrieval result. Count JSON-RPC envelopes and line endings separately, including failures. Tool setup and index receipts are additional. Cached verification alone never credits an edited byte. The observations below measure public evidence. They cannot establish latency superiority or agent behavior.

**Restart.** Rebuild the [original and retargeted controls](../../../../benchmarks/frontend-lab/trace-held-out-controls) from frontend-lab 1f7ac856af8054cdc1fedd9a9d54637fb2415771. The endpoint labels determine the active hook, command, release, state and render evidence. Astrograph read_source starts at the narrow Restart range (108–174 or 110–185), then reads active hook lines 28–38 and 116 and component lines 3, 49–51 and 96–116. The narrow replay rejects a shifted return or inactive hook. The wider original Restart control separately rejects swapped handlers. Optional citation labels fit differently across CLI and MCP. Check each present label against the actual endpoint, then compare the remaining evidence. The jCodeMunch probe reads the five fixed windows and requests importers of both hook paths in one call. The reported import matched before editing, still targeted use-flight.ts immediately after retargeting and matched use-paused-restart-flight.ts after explicit indexing. This route did not establish the handler chain. After an edit, test the previous hook as a negative control separately from the six productive calls.

**Catalog.** Use [dotnet/eShop f75cb1d7](stories/dotnet-project-binding.md). Discover MapCatalogApi in src/Catalog.API/Apis/CatalogApi.cs and attempt exact source. The 5,606-byte declaration exceeds the Astrograph excerpt limit. The comparator refused a 6,465-byte result. Include the failed attempt. Query references, then read the declaration, caller and global import lines (13, 26 and 3). Check identifier bytes [380,393) and [748,761) against the original files. After replacing the global namespace import with a CatalogOptions alias, repeat before and after explicit indexing. A syntax refresh cannot revalidate old compiler evidence.

The separate isolated compiler preparation used SDK 11.0.101 and scip-dotnet 0.2.14. Restore took 50.9 s. With networking disabled and no mounts, the original and edited preparations took 173.8 and 185.4 s including SCIP (91 and 77 s). These are loaded-host observations excluding image construction. Original Program.cs:26 was compiler verified. The edit caused CS1061. Astrograph rejected the obsolete record and cross-checkout record, returned the declaration with partial coverage and no calls on separate edited preparation, and kept the sibling unchanged. The comparator found no initial call without SCIP. After importing the original artifact, it reported src/HybridApp/MauiProgram.cs, which lacks the identifier. It retained that reference across the edit and syntax refresh. Separate edited preparation returned zero. Do not equate those results with a verified current edge.

### Full response costs

Each cell gives the sum of six complete response frames in bytes for cold, prepared in a new process, unchanged on that server, immediately edited, then explicitly refreshed. These totals exclude initialization, tools/list and preparation. The cold Catalog source route uses separately prepared compiler evidence where available.

| Route | Cold | Prepared | Unchanged | Edited | Refreshed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Restart 2.3.0 | 9154 | 9154 | 9159 | 9293 | 9293 |
| Restart 2.4.0 | 9154 | 9154 | 9159 | 9293 | 9293 |
| Restart 1.108.501 | 3598 | 3597 | 3603 | 2824 | 3663 |
| Catalog 2.3.0 | 2067 | 2067 | 2072 | 1658 | 1658 |
| Catalog 2.4.0 | 1962 | 1962 | 1967 | 1553 | 1553 |
| Catalog 1.108.501 | 3541 | 3723 | 4441 | 4134 | 4166 |

The Restart source windows matched six of six labels except on the comparator’s immediate edit (2/6). Its explicit index_folder restored 6/6. That recovery cost 2,824 + 1,022 + 3,663 response bytes and 13 calls. Initial indexing added 4,324 bytes. Catalog indexing added 4,217 bytes and refresh added 1,001. Both initial preparation receipts exceeded the retrieval cap. The immediate edited import line was stale in the comparator and recovered after explicit indexing. The relationship still failed, so there is no matched time to a correct complete compiler answer. Astrograph preparation wrote 328 Restart records with six unprepared. Refresh wrote two, reused 327, left six unprepared. Each CLI receipt was 112 bytes.

**Ordinary frontend.** Use two JS files with the same exported isPreviewVisible function returning true or false. Switch screen.ts from bright.js to dimmer.js and update README.md line 2. Preserve CRLF, a Unicode comment, the inactive file and quoted specifier bytes [33,46). Compare exact discovery and both import targets followed by TS and Markdown lines. Astrograph returned current source in five calls (2,783 cold and 2,788 edited bytes). With symbol discovery, both exact symbols, importer lookup and two line reads the comparator returned 2,966 cold and 3,145 immediately edited bytes. It omitted README throughout. The original import persisted until explicit refresh. Its line content omitted CRLF.

**Linked edits.** With the four-file Parcel fixture the installed comparator returned 2/4 current methods immediately and 4/4 after an ordinary read following a deliberate 31.008 s wait. Explicit indexing separately recovered 4/4. The sibling stayed current. Immediate rename and deletion still returned the old IDs. Explicit indexing cleared them. A malformed trailing class still allowed earlier methods, so indexed symbols cannot certify whole-file validity. Astrograph rejected stale handles immediately and retained the unchanged sibling.

**Accounting.** Measured tools/list replies were 18,014 and 4,700 bytes respectively. Compact serialization of the advertised tools arrays cost 3,676 and 1,034 cl100k_base tokens. For the cold six-call Restart route (2.3.0 and 1.108.501), concatenated content text per response totaled 2,263 and 758 tokens, while complete reply frames cost 2,559 and 976. The 2.4.0 replay measured 2,261 text and 2,557 wire tokens. These are local tokenizer measurements, with different relationship evidence. Do not add text to wire totals or charge schema tokens per turn. No provider sessions ran. Cached and uncached input, output and billed cost are unknown. Cached input would be a subset of provider input. Comparator internal work is unknown.


### Time to current evidence

These individual traces include concurrent work on the host. Use them to reproduce the sequence and account for setup, never to rank tools. Times in milliseconds sum monotonic request-to-reply intervals, including process launch through initialization and tools/list in each setup. They exclude fixture manipulation and client pauses. Each answer column includes the six calls above. For Astrograph, index after the cold answer. For the comparator, index before it. The Catalog comparator also paid 5,041 ms and 398 output bytes importing SCIP before restarting. The separate compiler build costs above apply even when a prepared artifact is supplied to the cold process.

| Route | Setup | Index | Cold | New setup | Prepared | Unchanged | Edit | Refresh | Retry |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Restart 2.3.0 | 20 | 4906 | 599 | 20 | 511 | 303 | 218 | 697 | 120 |
| Restart 2.4.0 | 7 | 934 | 98 | 7 | 93 | 60 | 57 | 128 | 57 |
| Restart 1.108.501 | 4974 | 19106 | 1963 | 14714 | 2209 | 312 | 231 | 5591 | 281 |
| Catalog 2.3.0 | 120 | 4591 | 1397 | 19 | 827 | 619 | 526 | 669 | 596 |
| Catalog 2.4.0 | 53 | 4454 | 1231 | 18 | 852 | 698 | 589 | 682 | 533 |
| Catalog 1.108.501 | 2265 | 8392 | 2559 | 5329 | 4876 | 179 | 145 | 4967 | 1519 |

The comparator reported the full profile, adaptive tiering off, relaxed freshness and summaries off. Its six advertised tools included order. Use order with the operation names above. Setup replies totalled 18,167 bytes per Astrograph server and 5,883 then 5,891 for the comparator. The immediate Astrograph edit already reached the current evidence boundary. The comparator took 6,103 ms of calls through Restart recovery (plus a separate 106 ms and 1,239 bytes for two inactive-hook controls). For Catalog charge 6,631 ms through the corrected line, with the wrong caller still outstanding. The ordinary delayed Parcel check spent 166 ms on five stale-route calls, 113 ms checking the sibling, 31,008 ms waiting and 524 ms on the next five calls. Those groups returned 3,984, 3,932 and 3,968 bytes respectively. The separate forced check after that delay cost 272 ms and 4,382 bytes for indexing and five calls. It does not measure immediate recovery.

### Historical controls and disposition

With each commit's own locked release installation on Intel, the pre-Oxc-removal control returned useFlight at [454,3863) on lines 20–117 for search and both named reads. It had no prepare-index. On the ordinary checkout the outline identified bright.js [21,65), declaration search returned zero, and read-source rejected --include. Current search found both declarations and the scoped Markdown read returned [11,47) including CRLF. The pre-Zig build could not provide complete Rust or Zig outlines.

[Independent lookup verification](https://github.com/mortenbroesby/astrograph/pull/752) 74995f84b1ca and [hosted checks](https://github.com/mortenbroesby/astrograph/actions/runs/49396621020) covered 1ce74c13, identical in tree to 3dd6b1bd. Seven additional 2.4.0 pairs reproduced the failed trial medians in ms for second C# (1.752 → 2.903), edited TS (2.011 → 3.200) and edited C# (1.718 → 2.923). Second selection discovery also exceeded 5.689 at 5.727. The installed delivered binary (SHA-256 83886e3168ec6a3d7b5cacfc94aeeb275f8c19463724a767c346d14af47afd2d) passed the same-size edit regression under network denial. Checksum corruption rebuilt four rows. With caching disabled the evidence remained current. Malformed source was unresolved, a valid empty file gave a miss, the 320-byte result preserved the count and omission, and the linked sibling still reopened its original bytes. Keep shared caller and Python reuse. Retain the current outline and lookup paths. The [parity inventory](../../../../engineering/backlog/174.md#feature-set-parity) records revisit conditions.

**Tight budget control.** With the same four Parcel files on a fresh isolated server, use order with local index_folder and summaries off, search_symbols for MeasureParcel with max_results 1 then 5, and verified get_symbol_source on Envelope's returned ID. With JSON formatting the three result objects were 324, 1,151 and 612 bytes (complete replies 359, 1,186 and 647). Even the one-hit result exceeded a 320-byte client limit. These were measured against the cap at the client. A count limit cannot enforce a byte budget. At 320 Astrograph returned zero excerpts or selections in 229 and 193 result bytes respectively (264 and 228 on the wire). Neither path earned a source answer at that limit.

**Outline decision.** A prepared outline used one read and parse per file, plus validation and a query in TS, a query in C#, or one walk in Rust and Zig. The four complete CLI outputs were 630, 632, 485 and 483 bytes. An exact TS hit cannot even supply the enclosing class alone. Keep the existing checked projections and avoid a new cache format.


## Installed resource evidence

The measurement host was a MacBookPro14,1 with Intel Core i5-7360U at 2.30 GHz, four logical CPUs and 8 GiB RAM. Use x86_64-apple-darwin, macOS 13.7.8, rustc 1.90.0 (1159e78c4). Export Cargo.toml, Cargo.lock, src, rust and LICENSE at each SHA. Use separate empty HOME, CARGO_HOME and CARGO_TARGET_DIR directories. Copy only the prepared Cargo registry cache, index and source into each Cargo home. From each export run the following with a new install root. The [native workflow](../../../../.github/workflows/engineering.yml) verifies both release hosts separately. These resource measurements describe Intel only.

```sh
export CARGO_NET_OFFLINE=true
/usr/bin/time -l sandbox-exec -p '(version 1)(allow default)(deny network*)' \
  cargo install --path . --locked --offline --root "$dest" --jobs 4
gzip -n -9 -c "$dest/bin/astrograph" > "$dest/astrograph.gz"
wc -c "$dest/bin/astrograph" "$dest/astrograph.gz"
```

| Revision | Cargo.lock SHA-256 | Executable bytes | gzip bytes |
| --- | --- | ---: | ---: |
| ed147c3c, 2.1.0 | 65bcee632c27cb785f2af508203f78177cb31335f4d87a1a9e8ff366ff243eeb | 13819816 | 4401602 |
| b263393b, 2.2.0 | 768bdeb2db9b69b3239b2d1168067d8c7288bf72562cd4ee89bdb314091a9dc0 | 19845312 | 5008759 |
| af383427, 2.3.0 | de5e9598f5ee9072847251adf3257f91ee9874367bc103d90aa44a767314f399 | 22277968 | 5279912 |
| d941c26c, immediate 2.4.0 baseline | a02f434f1a57797e54570f0283ff82809da79e23ae06ed9beada626aa39241a6 | 22277216 | 5282124 |
| 3d1fd337, delivered change | same as immediate baseline | 22277104 | 5280445–5280449 |

The additions between 2.2 and 2.3 cost 2,432,656 installed and 271,153 compressed bytes across the whole release. This includes other changes. The historical installs are size and behavior controls only. The pre-Oxc install used three jobs. The pre-Zig build reused prepared build artifacts. Apply the agreed limits to the immediate pair only.

First series in order, seconds of wall time / user CPU and maximum resident bytes from time -l. A1 386.48 / 1052.85 / 657821696, B1 384.90 / 1058.14 / 645238784, B2 414.26 / 1070.74 / 645304320, A2 215.10 / 698.04 / 645365760, A3 228.96 / 701.03 / 645308416, B3 214.33 / 700.95 / 673558528. The raw medians 228.96 → 384.90 failed. A long pause for integration and testing separated B2 from A2. Even identical baseline inputs changed from 386 to 215 seconds. Before repeating, fix the order AB BA AB with no intervening local builds or test suites, identical rules and no discarded outliers.

The persistent server passed the RSS limit. Under /usr/bin/time -l, start one fresh server per arm, discover the four Parcel selections, look up both names and open the TS selection. Repeat unchanged then edited with a new selection. Peak bytes were 21848064, 21893120, 21831680, 21819392, 21827584, 21860352, 21860352 versus 21880832, 21770240, 21798912, 21872640, 21823488, 21815296, 21794816. Median 21,848,064 → 21,815,296. Nearest-rank p95 was 21,893,120 → 21,880,832 bytes. All 22 phase medians passed. The CLI discovery median rose 57.998 → 60.341 ms, with a 78.724 ms maximum. No speedup claim.

The repeat used A at d941c26c and B at 3d1fd337, the identical tree of 1ecad052. Another checkout compiled and tested concurrently from 22:06 until its worker exited at 22:42:21 UTC. This affected QA1, QB1 and QB2. At 22:44 UTC, before QA2 completed, the sessions agreed to hold competing work and extend with BA AB to obtain three complete pairs without that overlap. All observations follow. The CPU column records the macOS speed limit at launch, in percent.

| Run | Wall s | User s | Peak bytes | Installed | gzip | CPU |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| QA1 | 788.94 | 1071.44 | 645300224 | 22277216 | 5282070 | 83 |
| QB1 | 854.59 | 1085.97 | 645345280 | 22277104 | 5280509 | 63 |
| QB2 | 662.26 | 1081.68 | 639139840 | 22277104 | 5280508 | 63 |
| QA2 | 394.71 | 1062.67 | 651169792 | 22277216 | 5282075 | 69 |
| QA3 | 391.82 | 1058.72 | 645259264 | 22277216 | 5282075 | 75 |
| QB3 | 374.0 | 1060.62 | 657494016 | 22277104 | 5280505 | 77 |
| QB4 | 373.2 | 1062.57 | 645320704 | 22277104 | 5280505 | 100 |
| QA4 | 373.42 | 1056.85 | 645296128 | 22277216 | 5282076 | 75 |
| QA5 | 373.68 | 1057.01 | 645287936 | 22277216 | 5282075 | 77 |
| QB5 | 378.38 | 1067.0 | 645300224 | 22277104 | 5280504 | 77 |

**Original six repeat builds including overlap (QA1–QA3 and QB1–QB3).** Median elapsed 394.71 → 662.26 s (+67.8%). User CPU 1062.67 → 1081.68 s. Peak 645300224 → 645345280 bytes. Installed 22277216 → 22277104 and compressed 5282075 → 5280508 bytes.

**Coordinated AB BA AB (QA3–QA5 and QB3–QB5).** Median elapsed 373.68 → 374.0 s (+0.1%). User CPU 1057.01 → 1062.57 s. Peak 645287936 → 645320704 bytes. Installed 22277216 → 22277104 and compressed 5282075 → 5280505 bytes.
The coordinated build p95 was 391.82 → 378.38 s. For the first series it was 386.48 → 414.26 s and for the six repeat builds including overlap it was 788.94 → 854.59 s. For three builds or seven calls per arm the nearest-rank p95 (rank rounded up) is the observed maximum. It describes these samples only.

All four limits passed under the hold. Use this series for the build decision. Retain the failed mixed-load medians as a warning against comparing builds across sessions.


<details>
<summary>Exact inputs for the paired Parcel measurements</summary>

Create an empty Git checkout. Write the following UTF-8 bytes with CRLF including the final newline, stage all four files and commit once. Change only the two same-length literals for the edited phase. The named method labels are Envelope [37,87), Crate [109,158), Satchel [36,98) and Pallet [123,186). Each pair starts on lines 3 and 8. Count from byte zero of each file. The Rust and Zig capacity methods belong to Bundle [49,79) and Tray [42,72). Reject local functions and Zig tests.

Parcel.ts

```text
// åbning 🚲
class Envelope {
  MeasureParcel(): string {
    return "blå";
  }
}
class Crate {
  MeasureParcel(): string {
    return "gul";
  }
}
```

Parcel.cs

```text
// vægt 📦
class Satchel {
    public string MeasureParcel() {
        return "rød";
    }
}
class Pallet {
    public string MeasureParcel() {
        return "grøn";
    }
}
```

parcel.rs

```text
// rute 🚲
struct Bundle;
impl Bundle {
    fn capacity(&self) -> u8 { 4 }
}
fn load() { fn local() {} }
```

parcel.zig

```text
// fragt 📦
const Tray = struct {
    fn capacity() u8 { return 7; }
};
fn load() void {}
test "excluded" {}
```

</details>


<details>
<summary>Seven alternating pairs for the delivered product, milliseconds and complete reply bytes</summary>

A is d941c26c. B is 1ecad052 (tree of 3d1fd337). Repeat the [Parcel sequence](stories/prepared-lookup.md#reproduce-the-decision) with A3 and B3 from the first series after the builds ended. Pairs start AB, BA, AB. Each side uses a fresh cache. For each phase the byte column includes the newline. A range includes both arms. Values below round to 0.001 ms. Compare medians before rounding.

| Call in order | Bytes | A samples | B samples | A → B median | A → B p95 | Median ceiling |
| --- | ---: | --- | --- | ---: | ---: | ---: |
| start | 17 | 7.448 6.849 6.768 5.927 6.628 6.135 5.996 | 6.684 5.888 6.308 7.339 6.170 5.939 5.871 | 6.628 → 6.170 | 7.448 → 7.339 | 7.628 |
| cold | 375 | 29.616 28.257 28.260 27.652 29.990 28.150 28.483 | 28.119 27.949 29.421 28.515 28.091 28.033 28.294 | 28.260 → 28.119 | 29.990 → 29.421 | 31.086 |
| prepare | 112 | 71.891 79.164 76.975 75.286 76.817 81.664 66.957 | 70.903 80.463 73.506 67.813 75.974 75.999 74.834 | 76.817 → 74.834 | 81.664 → 80.463 | 84.499 |
| reuse | 112 | 59.196 58.620 58.041 57.157 59.223 59.660 57.759 | 58.041 58.486 67.186 57.573 66.927 60.642 58.182 | 58.620 → 58.486 | 59.660 → 67.186 | 64.482 |
| discover | 715 | 60.518 57.998 56.640 55.868 56.921 58.321 59.699 | 58.745 60.341 78.724 57.295 74.080 56.806 62.613 | 57.998 → 60.341 | 60.518 → 78.724 | 63.798 |
| prepared | 375 | 29.150 28.292 28.292 29.128 28.360 28.355 28.313 | 28.403 28.235 36.126 31.524 31.670 28.363 28.135 | 28.355 → 28.403 | 29.150 → 36.126 | 31.191 |
| cs | 438 | 24.509 24.646 24.106 24.691 24.591 24.163 24.294 | 24.241 24.182 30.840 24.316 23.670 24.420 24.103 | 24.509 → 24.241 | 24.691 → 30.840 | 26.960 |
| 1-init | 153 | 7.255 6.588 6.694 6.616 6.582 6.619 6.718 | 6.591 6.472 7.757 6.645 5.924 6.388 6.368 | 6.619 → 6.472 | 7.255 → 7.757 | 7.619 |
| 2-tools | 18014 | 0.488 0.356 0.329 0.346 0.346 0.329 0.330 | 0.368 0.345 0.452 0.355 0.329 0.328 0.324 | 0.346 → 0.345 | 0.488 → 0.452 | 1.346 |
| 3-search_code | 1165 | 53.145 53.552 52.979 49.853 50.192 50.655 53.085 | 52.146 52.758 61.352 52.354 52.739 53.096 54.590 | 52.979 → 52.758 | 53.552 → 61.352 | 58.276 |
| 4-find_declaration | 508 | 1.722 1.774 1.787 1.845 1.728 1.714 1.784 | 1.789 1.786 2.993 1.703 1.859 1.805 1.785 | 1.774 → 1.789 | 1.845 → 2.993 | 2.774 |
| 5-find_declaration | 579 | 1.542 1.584 1.564 1.562 1.577 1.570 1.555 | 1.590 1.521 3.178 1.583 1.624 1.567 1.583 | 1.564 → 1.583 | 1.584 → 3.178 | 2.564 |
| 6-read_selected | 268 | 2.403 4.084 2.400 2.426 4.110 4.187 4.106 | 2.356 4.141 2.240 3.282 5.760 4.204 2.418 | 4.084 → 3.282 | 4.187 → 5.760 | 5.084 |
| 7-search_code | 1165 | 4.397 6.585 6.336 5.542 6.565 4.636 6.625 | 6.100 4.706 5.215 4.554 4.798 6.593 4.227 | 6.336 → 4.798 | 6.625 → 6.593 | 7.336 |
| 8-find_declaration | 508 | 1.801 1.975 2.278 1.823 2.189 2.199 1.960 | 1.789 1.835 1.621 2.175 1.969 1.936 1.840 | 1.975 → 1.840 | 2.278 → 2.175 | 2.975 |
| 9-find_declaration | 579 | 1.696 1.757 2.177 1.742 2.089 1.927 1.708 | 1.735 1.712 2.196 1.970 1.764 1.765 1.766 | 1.757 → 1.765 | 2.177 → 2.196 | 2.757 |
| 10-read_selected | 269 | 2.398 4.118 2.420 4.102 2.600 2.398 4.161 | 4.126 2.371 3.192 1.909 4.066 2.369 2.371 | 2.600 → 2.371 | 4.161 → 4.126 | 3.600 |
| 11-read_selected | 97 | 4.192 2.466 4.142 3.857 4.148 2.411 2.458 | 4.180 2.498 1.747 4.962 3.569 1.866 2.596 | 3.857 → 2.596 | 4.192 → 4.962 | 4.857 |
| 12-find_declaration | 509 | 1.873 1.867 2.268 2.181 2.210 1.866 1.872 | 2.170 1.862 1.658 1.888 1.947 1.910 1.860 | 1.873 → 1.888 | 2.268 → 2.170 | 2.873 |
| 13-find_declaration | 580 | 1.731 1.737 2.091 3.552 1.783 1.767 1.726 | 1.726 1.765 2.415 1.890 1.918 1.837 1.717 | 1.767 → 1.837 | 3.552 → 2.415 | 2.767 |
| refresh | 112 | 66.048 68.022 63.419 71.594 65.754 61.877 67.224 | 65.936 66.312 67.314 66.240 67.607 65.590 70.255 | 66.048 → 66.312 | 71.594 → 70.255 | 72.653 |
| refreshed | 375 | 27.499 27.814 29.049 30.288 27.364 27.927 29.814 | 27.687 28.377 29.657 27.985 30.698 27.878 28.699 | 27.927 → 28.377 | 30.288 → 30.698 | 30.720 |

</details>
