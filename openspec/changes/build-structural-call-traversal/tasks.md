## 1 Structural discovery

As a developer changing a function, I want unrelated typed data and utility declarations to leave the verified caller visible.

- [x] 1.1 Reproduce the typed and utility failures on the merged build and record the plain control, both orders and unlimited retry in [the design](design.md#frozen-controls).
- [x] 1.2 Turn the three controls into an executable CLI and persistent MCP replay with independent byte labels. Retain the 1,602-file regression and force genuine exhaustion with relationship work.
- [x] 1.3 Replace the inert syntax whitelist with checked structural facts. Defer unnecessary binding passes, charge visits and retain exact source for revalidation.
- [x] 1.4 Prove selected and imported declaration providers still resolve in both orders. Test missing and ambiguous providers, aliases, dynamic scope, unresolved counts and malformed input. Run the exact-candidate gate and independent review.

## Structural replay

- [x] The #735 delivery owner ran `cargo build --release --locked` and `python3 -B rust/tests/call_impact_pressure.py target/release/astrograph` on [the integrated squash](https://github.com/mortenbroesby/astrograph/commit/fbf921d79694c8d6697075cd926ae0ba60196805) from [#760](https://github.com/mortenbroesby/astrograph/pull/760). The release executable matched reviewed head `524cc185` with SHA-256 `bdcbfe0092ebe50e8d8d6972cf9baf66ca9b0d6318c5165adc3e69c358376ea9`.

The small control and both filename orders of the 1,602-file, plain, typed and utilities cases produced complete supported coverage in CLI and persistent MCP. The sole call was `target()` at bytes [68, 76) in the expected file. Real local calls exhausted default visits. Unlimited visits recovered the caller, subsequent omitted and false options restored the default, and 2,001 files remained partial. [Hosted tests](https://github.com/mortenbroesby/astrograph/actions/runs/49486849534/attempts/2) covered provider resolution, ambiguity and missing providers. Independent review passed.

## 2 Targeted traversal

As a developer tracing a hook, I want relevant imports and their upstream callers examined before disconnected call graphs.

- [x] 2.1 Automate the [failing mixed checkout](design.md#mixed-call-control) with unrelated real calls, a renamed import, a named re-export and an upstream caller with no target spelling. Permute filenames and discovery order.
- [x] 2.2 Extend structural facts into a reverse candidate index. Traverse from the selected identity one depth at a time with deterministic ties and cycle handling.
- [x] 2.3 Verify the same exact routes for depth one and two, decoys, duplicate names and package imports. Record any remaining partial reasons and merged replay.

## Targeted replay

- [x] The #735 delivery owner ran `cargo build --release --locked` and `python3 -B rust/tests/call_impact_pressure.py target/release/astrograph` on [the integrated squash](https://github.com/mortenbroesby/astrograph/commit/b3b4defd3b7c52a6c49b69b6ac72867681c379da) from [#763](https://github.com/mortenbroesby/astrograph/pull/763). The release executable matched reviewed head `99690fdf` with SHA-256 `99282b64e35f0ebafb01ff6c6de263f4bfda36bc10f490be76b54fcc0aa30afb`.

CLI and persistent MCP agreed on all four 604-file combinations of noise prefix (`0000`, `zzzz`) and creation order (forward, reverse). At depth one, `middle.ts::middle#function` called the target through the renamed import and barrel at `run()` bytes [69, 74). Depth two added `entry.ts::entry#function` at `middle()` bytes [60, 68) followed by the same direct hop. Both depths reported partial coverage because the remaining analysis exhausted AST visits. Unlimited visits completed with zero unresolved relationships and the next default MCP call restored the bounded result.

The small control and both orders of the 1,602-file, plain, typed and utilities fixtures retained complete supported coverage and `target()` at [68, 76). Under genuine call pressure the default retained that caller with partial coverage. Unlimited visits completed, omitted and false options restored the default, and 2,001 files still exceeded the file limit. [Hosted checks](https://github.com/mortenbroesby/astrograph/actions/runs/49497512908) and independent review passed. These controls do not establish completeness on the original field checkout.

## 3 Demand driven resolution

As a reviewer, I need a verified route and an honest account of what could not be checked.

- [x] 3.1 Measure binding passes, source reads and resolver lookups on connected and disconnected modules. Pin denominators and pre-change results.
- [x] 3.2 Resolve each necessary binding and destination once per snapshot. Preserve unsupported import and global unresolved accounting, package proofs, proof bounds and currentness.
- [x] 3.3 Test exact and exceeded limits, ambiguous exports, shadowing, stale sources, persistent edits and package retargeting. Require fewer unrelated binding passes with unchanged evidence and publish the merged comparison.

## Resolution replay

- [x] The #735 resolution owner repeated the [resolution controls](design.md#resolution-controls) on [the integrated squash](https://github.com/mortenbroesby/astrograph/commit/9663ec33e5e85e8b9b7d6c25ddeb41e39c670b89) from [#766](https://github.com/mortenbroesby/astrograph/pull/766). Two runs of each case agreed. The uninstrumented release matched reviewed head `e87646a6` with SHA-256 `4365cba8c03ba3b6e6190c3ddf780c68226d3e3f27835651dd58d065389d827c`. Independent rebuilds matched the baseline and candidate probe binaries and the uninstrumented candidate byte for byte.

| Per default request, `70aaa79b` → `9663ec33` | Binding passes | Source reads | Module lookups | Destination searches | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: |
| Connected, 4 files | 4 → 4 | 8 → 8 | 2 → 2 | 3 → 2 | 0 → 0 |
| Disconnected imports, 47 files | 47 → 6 | 94 → 94 | 44 → 44 | 5 → 3 | 1 → 1 |
| Ambiguous provider, 47 files | 47 → 6 | 94 → 94 | 44 → 44 | 5 → 3 | 3 → 3 |

The 40 unused modules and one missing import required no binding pass. The missing import still counted once. Both calls to the ambiguous provider counted separately despite sharing one failed search. CLI JSON matched the baseline byte for byte and persistent MCP returned the same evidence. The connected case completed and both extended cases reported partial coverage. These are operation counts on the three fixtures.

The uninstrumented `cargo build --release --locked` and `python3 -B rust/tests/call_impact_pressure.py target/release/astrograph` replay retained `run()` at [69, 74) and the upstream `middle()` at [60, 68) in all four mixed orders. Both depths reported partial coverage on visit exhaustion and unlimited retries completed. The small, 1,602-file, plain, typed and utilities controls passed, as did genuine exhaustion, default restoration and the 2,001-file limit. [Hosted tests](https://github.com/mortenbroesby/astrograph/actions/runs/49557650629/attempts/2) covered persistent edits, package retargeting and visit boundaries.

## 4 Shared relationship operations

As a refactoring developer, I want consistent source identities across references, callers and callees.

- [x] 4.1 Capture separate expected edges and byte spans for calls, callback-only references, aliases, local shadowing, cycles and same-name symbols across linked worktrees.
- [x] 4.2 Move direct callers and callees to shared structural discovery and proof primitives. Verify path and change-impact behavior independently.
- [x] 4.3 Migrate references, retain non-call uses and remove redundant scans after differential CLI and MCP tests. Document each operation's partial semantics and replay on main.

## Relationship replay

- [x] Ran `cargo build --release --locked` on [the integrated squash](https://github.com/mortenbroesby/astrograph/commit/51e6840ae73e3687ca63ab3624b297ab46215ccd) from [#769](https://github.com/mortenbroesby/astrograph/pull/769). Release SHA-256 was `7d9eced43ec662cce2542edf3f5a4fdb05676a5bbd0a6cc3aefd68f994801e30`.

Run `python3 -B rust/tests/worktrees.py target/release/astrograph SemanticReferencesTests.test_shared_relationships VerifiedCallPathTests.test_linked_cycle_retarget_and_negative_evidence WorktreeSearchTests.test_multi_file_change_impact`. All three passed. The [relationship controls](design.md#relationship-controls) returned three calls and four references before retargeting. The edited checkout retained only the local call and reference. The other checkout kept its original evidence. Across linked checkouts and persistent edits, 100 complete JSON comparisons matched the story 3 release.

With 650 unrelated modules of 600 constants each alongside a target and importer, the story 3 release exhausted AST visits and lost both results. The integrated build returned one caller and one reference with supported-subset coverage. Adding 16,385 unrelated calls in the destination preserved the resolved callee without exhausting candidate edges.

Run `python3 -B rust/tests/call_impact_pressure.py target/release/astrograph`. CLI and MCP returned the exact call at [68, 76) in the small control and both filename orders of the 1,602-file, plain, typed and utility fixtures. All four mixed orders retained the expected routes with partial coverage at the default AST limit. Uncapped retries recovered the exhausted control, the next MCP request restored defaults and 2,001 files remained partial on both surfaces.

## 5 Real checkout qualification

As a maintainer, I want evidence that the change improves actual refactoring decisions.

- [ ] 5.1 Pin authorized JS and TS checkout revisions, representative tasks, tool versions, cache conditions and source-derived answers before measuring. Include #735 field evidence only if available and authorized.
- [ ] 5.2 Compare the prior release, merged build and separately invoked JCodeMunch on matched tasks. Report exact cited relationships, missing and false edges, coverage, cold and warm timings, memory and work counts. Mark unsupported comparisons explicitly.
- [ ] 5.3 Publish reproducible results, a retain or revise decision and remaining gaps. Keep the original field issue separate until its imports and configuration are verified.
