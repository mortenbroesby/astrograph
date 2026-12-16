## 1. Reproduce the developer's missing evidence

The [three-build relationship baseline](../../../comparisons/jcodemunch/frontend-lab.md#relationship-baseline-before-shared-indexing) completes 1.1 and 1.2. The private replay verified 276 records and rejected 14 grading mutations. Keep the two missing workspace uses, configuration stop and nested invocation separate when comparing live and indexed answers.

[Scheduling scan results](../../../benchmarks/local-index/compact-relationships.md) cover part of 1.3–1.5. The [branch and lookup trials](../../../benchmarks/local-index/compact-relationships.md#do-worktrees-benefit-from-sharing-changes-beyond-main) cover part of 1.7 and 2.7. Full cost attribution, durable sharing and lifecycle checks remain open.

- [x] 1.1 Freeze the [five Frontend Lab questions](../../../comparisons/jcodemunch/frontend-lab.md), full tree, labels, tool and binary identities before candidate work. Verify all fourteen uses by bytes, eight production sites, six test sites and separate named, nested and value-only controls. Reject a grader that accepts imports, swapped owners or incomplete citations.
- [x] 1.2 Automate the preparation, twelve-file, link, relative-import and 15/16/17-directory interventions. Reproduce each independent failure on the pinned build through public adapters and retain private raw receipts.
- [ ] 1.3 Instrument discovery, hashing, decoding, syntax extraction, proofs, reporting and disk writes in a benchmark build. Verify instrumented and release replies match. Freeze resource ceilings and the timing protocol before tuning.
- [ ] 1.4 Protect the [current-source result](../../../comparisons/jcodemunch/indexing.md#roadmap) with a public restored-time edit, same-name decoy, unchanged linked sibling and malformed input. Verify the current owner and exact bytes after restart and in a persistent session. Require explicit partial coverage on invalid syntax.
- [ ] 1.5 Replay the [worktree sequence](worktree-reuse.md) and separate parsing from live reads and proof. Include duplicated paths, branch switch, untracked additions and a revert. Measure concurrent clients and idle cost. Respect the [R4 and R5 gates](../../../engineering/backlog/174.md#retrieval-roadmap) for shared storage. Require repeated work above the frozen margin on both Frontend Lab and .NET before extending it.
- [ ] 1.6 Automate the [three- and six-client controls](worktree-reuse.md#three-or-more-agents) with shared and isolated caches. Freeze one writer, uncoordinated starts and coordinated starts. Check simultaneous MCP reads and explicit preparation, contention, registration gaps, duplicate parses, interrupted writers and per-client time to current evidence.
- [ ] 1.7 Reproduce the [four architecture alternatives](../../../comparisons/worktree-indexing.md) with pinned and moving main, branch divergence, duplicate edits, deletes, merge and revert. Compare equal current answers and measure retained storage and maintenance, including the cost of reconstructing live membership.
- [ ] 1.8 Replay the [retention controls](retention.md) with a fake clock and shared worktrees. Freeze pressure thresholds, grace, per-pass costs and acceptable refill cost. Record active misses, cold returns and actual disk growth separately.

## 2. Pay once for syntax

[Two-agent reference handoff](../../../benchmarks/local-index/compact-relationships.md#can-a-second-agent-inherit-import-analysis) informs 2.1, 2.4 and 2.5. Keep session-local reuse. Sharing helped after restart but missed the sustained-session margin. The .NET gate and generation-safe storage remain open. [Two divergent declaration writers](../../../benchmarks/local-index/mixed-preparation.md#do-two-divergent-agents-need-a-longer-writer-wait) converged within two waves on the measured inputs. Retain immediate fallback under 2.6.

The [coordination experiments](../../../benchmarks/local-index/coordination.md) cover part of 2.4, 2.6 and 2.7. Keep independent startup. Across [four rounds of edits](../../../benchmarks/local-index/coordination.md#should-agents-keep-their-mcp-sessions-open), keeping sessions open beat restarting with a snapshot. The file helped when restarts were unavoidable. [Producer interruption](../../../benchmarks/local-index/coordination.md#does-losing-a-producer-strand-the-other-worktrees) recovered the abandoned record but failed to transfer the complete set reliably to six agents. [Shared additions](../../../benchmarks/local-index/coordination.md#can-new-sessions-recover-what-the-base-lacks) helped on incomplete bases. [Starting empty and retiring snapshots](../../../benchmarks/local-index/coordination.md#what-if-agents-pay-to-build-and-retire-snapshots) saved time across restarts but lost to continuing sessions. [Snapshot selection on revert](../../../benchmarks/local-index/coordination.md#which-snapshot-should-a-returning-worktree-use) recovered both variants while available. [Bounded merging](../../../benchmarks/local-index/coordination.md#does-merging-pay-for-itself) prevented loss under pressure in the single-edit control but saved less than 1%. Keep 1.7 and 2.4–2.8 open for generation ownership, fair publication, sustained edits and overflow, lost demand under contention, automatic repair and the cross-project gate.

[Reset and publication races](../../../benchmarks/local-index/snapshot-reset.md) cover part of 2.3 and 2.6–2.8. A checkout lock isolated cooperating resets. Two tagged slots protected active readers and bounded repeated resets on one identity. Keep replacement races, cleanup across roots, nonparticipating clients and measured overhead open.

- [ ] 2.1 Extract bounded dialect-aware facts through the existing Tree-sitter passes. Compare spans, unknown constructs, aliases and forwarding with live analysis. Demonstrate that no shared declaration or lexical behavior changes.
- [ ] 2.2 Extend preparation and inventory with separately checked relationship accounting. Test initial writes, unchanged reuse, cross-process hits, one edited file, cancellation, oversized inputs, disabled storage and unwritable storage.
- [ ] 2.3 Exercise same-size edits with restored timestamps, checkout replacement, ignore changes, concurrent reset, eviction, corrupt records and forged omissions. Require live recovery or explicit uncertainty and no sibling contamination.
- [ ] 2.4 Compare shared parsing at explicit preparation with bounded capture during an existing request and publication after flush. Check busy workers, blocked storage, failed delivery, reset and shutdown. Report first response and total cost including CLI exit. Reject speculative work that violates the frozen bounds.
- [ ] 2.5 Verify compatible linked worktrees reuse every valid unchanged record, rebuild only one changed file and reuse the original on revert. Require different local destinations for identical importers where appropriate. Test generation isolation after reset and prove a dropped warmup cannot hide a use.
- [ ] 2.6 Coordinate bounded publication across processes. Test three and six agents on shared and divergent checkouts. Require the single-writer reuse baseline after convergence, per-root registration, bounded foreground fallback, no starvation under repeated batches, recovery after writer death and no stale publication after reset. Compare against serialization before considering a daemon.
- [ ] 2.7 Compare batched reconstruction and parent-derived reverse lookups under the same concurrent workload. Test owner swaps, manifest-only edits, branch movement, reset during publication, pruning with active readers and a missing parent. Record a retain or reject decision separately for overlays and any coordinator.
- [ ] 2.8 Implement automatic pressure-based reclamation and bounded diagnostics. Verify six clients, shared ancestors, quiet readers, clock changes, stopped writers, an interrupted cleaner, disabled caching, generation resets and automatic refill. Demonstrate bounded physical usage or safe deferral and eventual recovery after protection ends.

## Retention experiment

[Two-worktree snapshot pressure](../../../benchmarks/local-index/snapshot-reset.md#can-two-worktrees-share-a-fixed-snapshot-budget) informs 1.8 and 2.8. Prefer the same checkout’s obsolete generation and pin a stable slot before opening its data. A late lock exceeded the test budget through an unlinked open file. These controls cover private reference snapshots only. Shared storage qualification, total cache accounting, grace and production cleanup remain open.

[Repeated resets in two worktrees](../../../benchmarks/local-index/snapshot-reset.md#what-grows-when-a-worktree-resets-repeatedly) exposed duplicate declaration and lexical records. Replacing identical private content in place saved 71% after six resets on both projects. Keep 1.8 and 2.8 open for distinct content, abandoned checkouts, stopped writers and a total budget.

[Six-reader declaration trials](../../../benchmarks/local-index/retention.md) cover part of 1.8. Both histories kept all known active keys. Foreground searches added records outside the prepared sets. [Tracking actual reader keys](../../../benchmarks/local-index/active-readers.md) protected both projects but periodic cleanup forced reparsing. [Automatic pressure trials](../../../benchmarks/local-index/automatic-pressure.md) recovered capacity at session close. [Continuous traffic](../../../benchmarks/local-index/reader-priority.md) kept warm declaration readers productive with a bounded memory cache but missed the setup-inclusive performance gate. [Reader saturation](../../../benchmarks/local-index/reader-priority.md#what-happens-when-every-reader-slot-is-busy) favored individual slots over a shared lock. [Shared overflow slots](../../../benchmarks/local-index/reader-priority.md#can-extra-readers-share-protection) protected more readers but delayed eviction after one owner left. [Returning agents](../../../benchmarks/local-index/reader-priority.md#can-a-returning-agent-refill-the-store) saved time with grouped background writes and a bounded retry. Six eShop clients still left gaps. Keep 1.8 and 2.8 open for admission beyond capacity, shutdown cost, real storage budgets, races and diagnostics.

## Declaration refill replay

The coordinator owns candidate evidence and merged replay for `batch-declaration-warmup` under 1.8, 2.6 and 2.8. Keep automatic cleanup disabled.

- [x] Before submission run Rust boundary, rollback and retry tests and public refill, restart, isolation, cache reset, interruption, lexical and concurrent preparation regressions. Confirm a disposable build without transaction atomicity fails the rollback test.
- [x] Before verification compare locked base and candidate releases using the [refill protocol](../../../benchmarks/local-index/reader-priority.md#can-a-returning-agent-refill-the-store) including all single-client, contention, disabled, warm and three- and six-client checks. Require every cell to pass without trimming.
- [x] Save revisions, release digests, fixture identities, individual timings, counts, reply hashes, failure probes and mutation evidence in ignored `target/declaration-refill/results.md`. Bind the exact release and candidate to the [controller receipt](../../../engineering/controller.md#declare-mechanical-launch-prerequisites).
- [x] Verify the integrated tree, rebuild the squash, repeat public regressions and repeat the comparison against the same base. Publish aggregates and retain only if the same gates pass. Otherwise revise or revert.

[Merged replay of #822](../../../benchmarks/local-index/reader-priority.md#merged-declaration-refill-replay) retained grouped writes and a bounded retry. All twelve comparisons passed. Concurrent returns can still leave gaps. Keep 1.8, 2.6 and 2.8 open for pressure, fairness and lifecycle checks.

## Reader contention replay

The coordinator owns evidence and merged replay for `recover-declaration-writer` under 1.6 and 2.6. Scope is explicit declaration preparation. Keep the broader relationship and fairness work open.

- [x] Before submission run focused Rust tests and public contention, interrupted writer, three and six client, rollback and restored-time regressions. Block each database separately. Require bounded failure with accurate counts under sustained contention and recovery after release. In a disposable build disable retries and demonstrate a failing recovery assertion. Check generation reset and identity replacement during retry.
- [x] Before independent verification repeat the [concurrent writer comparison](../../../benchmarks/local-index/mixed-preparation.md#can-the-writer-recover-without-blocking-readers) on locked base and exact candidate releases. Use the same base readers on both sides, three and six clients on both full projects, six alternating pairs per cell. Require all 648 replies to match, every candidate registration selectable, single-writer prepared (written plus reused) and unprepared path counts with the split allowed to vary, fewer preparation failures overall and at most 10% paired median increase in first-round and total times per cell. Keep all pairs and resource limits. Stop and revise on failure.
- [x] Retain revision and release hashes, raw timings, counts, reply hashes, read-only scoring, both authenticated fixtures and failure controls in ignored `target/reader-contention/`. Summarize in `results.md` there and bind the candidate binary in the controller replay receipt.
- [x] Verify the integrated tree, rebuild the squash, repeat the public regressions and comparison against the same base. Retain only after the same checks pass. Publish aggregate results and reconcile the task separately.

[Merged replay of #803](../../../benchmarks/local-index/mixed-preparation.md#merged-reader-contention-replay) retained bounded recovery on both projects. Every tested writer registration succeeded under concurrent lookup. Fairness and relationship publication remain open.

## Batch preparation replay

The coordinator owns candidate evidence and merged replay for `batch-declaration-preparation` under 2.6. Keep the existing shared declaration store. Fairness, reset and relationship publication remain open.

- [x] Before submission run the Rust rollback and bounds tests and the public preparation regressions with three and six clients. Force a write failure inside a group. In a disposable copy remove transaction atomicity and require the rollback test to fail. Check duplicate accounting, blocked commits, live lookup, retry and killed writer recovery.
- [x] Before verification compare locked base and candidate releases over six alternating pairs on each project using [bounded preparation writes](../../../benchmarks/local-index/prepared-edits.md#bounded-preparation-writes). Keep all pairs. Require identical preparation results and raw replies including the untouched sibling. Require paired median total savings of at least 15% and 20 ms, at least five wins and at most 25% paired median peak RSS growth on each project. Reject any operation over 30 seconds or process RSS or final store over 1 GiB.
- [x] Save revisions, binary digests, individual timings, CPU, RSS, disk, reply hashes, failure probes and negative control in ignored `target/batch-preparation/results.md`. Bind the exact release and candidate to the [controller receipt](../../../engineering/controller.md#declare-mechanical-launch-prerequisites).
- [x] After integration verify the reviewed tree, rebuild and repeat the public regressions, recovery and six pairs on both projects against the original base. Publish aggregates and retain only if the same gates pass. Otherwise record the failure and revise or revert.

[Merged replay of #800](../../../benchmarks/local-index/prepared-edits.md#merged-preparation-replay) retained grouped writes. The integrated release cleared both project thresholds and recovered after contention and writer interruption.

## Impact session replay

The coordinator owns the release comparison and merged replay for `reuse-impact-session-syntax`. Scope is the initial scheduling scan in one MCP session. The broader preparation, relationship and storage gates stay open.

- [x] Before submission, run the focused Rust and public worktree regressions. In a disposable copy force all admissions to miss. Require the focused reuse assertion to fail. Record the mutation and failing assertion.
- [x] Before verification, build the locked release on the exact candidate and its base. Set `ASTROGRAPH_NO_CACHE=0` for pressure and timing. Run `python3 -B rust/tests/call_impact_pressure.py target/release/astrograph`. Compare six alternating base/candidate pairs using the [ten-query workload](../../../benchmarks/local-index/compact-relationships.md#ten-queries-in-one-session), fresh private homes and normal caching on both sides. Match every raw reply and decoded baseline including coverage. Include startup and exit. Require paired median savings of at least 15% and 20 ms, five wins and at most 25% median paired peak RSS growth. Keep the 30-second per-call and 512 MiB per-process limits. Record SHAs, binary digests, individual times, reply hashes, memory, checks and negative control in ignored `target/impact-session/results.md`. Bind the exact candidate and release SHA-256 in the [controller receipt](../../../engineering/controller.md#declare-mechanical-launch-prerequisites). Reject or revise on failure.
- [x] After integration, verify the reviewed tree, rebuild the merged release and repeat the public regression, pressure test and comparison against the same base. Retain the change only with exact evidence and a repeated benefit. Publish permitted aggregates, record any reversal and reconcile the task separately.

[Merged replay of #797](../../../benchmarks/local-index/compact-relationships.md#merged-session-replay) retained the session optimization. The rebuilt release passed the current-source and installed package tests, CLI and MCP pressure, recovery and the independent file limit. Keep the remaining story 2 work open, including durable storage and retention.

## Prepared method replay

- [x] Replayed [#788](https://github.com/mortenbroesby/astrograph/pull/788) at `a99216793099e31894af592a78bd029a0e4f5b3f`. Ran `cargo build --release --locked` and `python3 -B rust/tests/worktrees.py target/release/astrograph WorktreeSearchTests.test_prepared_method_rediscovery -v`. The old selection refused without an excerpt. CLI and MCP returned the edited Envelope method at bytes [37,87) while warm and after restart, and the original in the sibling. Malformed input stayed partial. Two disposable copies substituted the original expectation separately after the save and restart. Both failed at the CLI excerpt comparison.
- [x] [R4 measured setup and edits on both projects](../../../benchmarks/local-index/prepared-edits.md). Retain preparation once for repeated declaration queries. Leave 1.4 open for owner changes and 1.5 open for the relationship workload. Repeated reads alone do not qualify wider storage.


## Concurrent preparation replay

- [x] Replayed [#783](https://github.com/mortenbroesby/astrograph/pull/783) on integrated squash `3ff5e1b0947248d1633fc558d831830a37dfd313`. Ran `cargo build --release --locked` and `python3 -B rust/tests/worktrees.py target/release/astrograph WorktreeSearchTests.test_concurrent_index_preparation -v`. The test passed.
- [x] Started three and then six simultaneous `prepare-index` clients across three linked [Frontend Lab](../../../comparisons/jcodemunch/frontend-lab.md) roots at `1f7ac856af8054cdc1fedd9a9d54637fb2415771`, with a fresh shared store per round. Each round wrote 328 records in total. Every client accounted for 328 written plus reused, reported six unprepared files and recorded inventory. All three roots were selectable.
- [x] In each round, renaming `focusKey` to `focusNow` with restored mtime wrote one record. Only the edited root returned the new declaration at line 18. Reverting reused 328. In a separate cold run, killing the writer left 12 reusable records. The next client wrote 316 and both siblings reused all 328 without cleanup.

This covers declaration preparation. The [mixed reader comparison](../../../benchmarks/local-index/mixed-preparation.md) extends the declaration controls. Fairness, reset races and relationship publication remain open.


## 3. Find relevant consumers before validating directories

- [ ] 3.1 Use one planner for live and prepared facts across hierarchy, references and impact. Verify order independence with more than sixteen unrelated directories importing another export and true partial results with excess relevant directories.
- [ ] 3.2 Measure an unchanged restart with zero structural re-extraction of valid prepared records and zero binding passes in proven unrelated modules. Check selected evidence against the live oracle and count fallback work separately.
- [ ] 3.3 Replay the 1,602-file fixture, mixed orders, true exhaustion, tiny responses, verified paths, outgoing destinations and change impact. Check uncapped impact still obeys file, byte, configuration and edge limits.

## 4. Resolve the real workspace

- [ ] 4.1 Verify literal .ts and .tsx exports in source-only and installed workspaces. Reject competing packages, unsupported conditions, unsafe links, ambiguous paths and stale configuration through retarget and restart tests.
- [ ] 4.2 Share workspace proof across references, incoming and outgoing calls and impact. Recover both missing focusKey identifiers and all fourteen use lines with zero unrelated references. Keep calls inside anonymous callbacks separate from named edges.

## 5. Show invocation sites inside callbacks

- [ ] 5.1 Add anonymous boundary and optional lexical context to typed site evidence. Check argument, JSX, object property, nested callback, shadowing, value-only and alias cases. Verify no invented named edge or impact route.
- [ ] 5.2 Verify all fourteen invocation sites on Frontend Lab, including the six test uses. Preserve the three independently confirmed direct named sites. Verify CLI and MCP where available, exact response bounds and explicit omissions.

## 6. Decide whether to retain the refactor

- [ ] 6.1 Repeat on the integrated release with isolated storage, at least three counterbalanced runs, new and persistent clients, and an edit between warm queries. Compare live, prepared, prior release, pinned baseline and separately invoked JCodeMunch. Record cold setup, warm median and p95, peak RSS, disk, work counters, missing and false sites, unresolved scope and unsupported comparisons.
- [ ] 6.2 On matched evidence require identical verified live and prepared sites, no spurious edges, and lower median warm time per operation plus lower total time including setup over three five-symbol sweeps versus the same build live. Report break-even and the remaining gap to JCodeMunch. Freeze sample size and noise handling in 1.3. If any gate fails, record a revise decision and the measured bottleneck.
- [ ] 6.3 Publish permitted aggregate results, independent review and merged replay. Reconcile the original structural qualification checklist separately. Keep the #735 field question open without its own source evidence.

## Reference session replay

The coordinator owns release evidence for `reuse-reference-session-syntax` under 2.1. The [private trial](../../../benchmarks/local-index/compact-relationships.md#excluding-unrelated-imports) supports testing this in one session. Shared storage, coverage improvements and .NET remain separate.

- [x] Before submission, run the focused Rust and public worktree regressions. Force all admissions to miss in a disposable copy and require the reuse assertion to fail.
- [x] Before verification, build locked releases of the exact candidate and base. Repeat the ten reference requests in the private trial with normal caching on both sides and fresh private homes. Require identical raw replies, decoded controls and current byte spans. Use six pairs in AB BA BA AB AB BA order including initialization and exit. Require paired median savings of at least 15% and 20 ms, five wins and no more than 25% median paired peak RSS growth. Enforce 30 seconds per request and 512 MiB per process. Record revisions, binary digests, individual times, reply hashes, memory, checks and mutation in ignored `target/reference-session/results.md`. Bind the exact candidate and release digest in the [controller receipt](../../../engineering/controller.md#declare-mechanical-launch-prerequisites).
- [x] After integration, verify the tree, rebuild and repeat the public regression and comparison against the same base. Retain only on exact evidence and repeated benefit. Publish permitted aggregates, record any reversal and reconcile the contract separately.

[Release replay of #810](../../../benchmarks/local-index/compact-relationships.md#merged-reference-replay) passed at `f6c667b7`. Retain the session table. Keep 2.1 open for broader relationship facts and the shared storage gate.

## Superseded preparation replay

The coordinator owns release evidence for `stop-obsolete-preparation` under 2.6 and 2.8. In [#827](https://github.com/mortenbroesby/astrograph/pull/827) ordinary preparation added 312 obsolete rows after a successful reset in both measured resume histories. The inventory correctly rejected registration. Stop wasted work when an explicit preparation observes a newer generation. A reset can still overlap an already admitted group.

- [x] Before submission, exercise a deterministic reset between groups, duplicate and tail accounting, unchanged and sibling generations, unavailable inventory and the existing preparation and registration tests. Removing the generation check in a disposable copy must break the regression.
- [x] Before verification, compare locked release builds of the base and candidate. On three linked Frontend Lab roots prepare all, reset one and start its preparation. After the first new rows commit, stop the writer, confirm suspension and reset again. Read the row count while stopped. Resume twice and kill once in separate stores. Require at most one already admitted group of 16 extra rows on resume, partial coverage and unavailable registration, untouched reset counters, cold rebuild and warm sibling. Repeat on the integrated tree. Record unobservable counts separately if a stopped database transaction prevents reading and obtain two observable resumes.
- [x] Check ordinary cold then warm preparation on Frontend Lab and eShop in six pairs per project, AB BA BA AB AB BA with fresh private storage per arm. Require equivalent accounting and registration. Reject a paired median regression exceeding both 10% and 20 ms on either cold or warm preparation per project. Record revisions, binary hashes, commands, results and negative control in ignored `target/obsolete-preparation/results.md` and bind the release to the candidate receipt. After integration verify the tree, repeat the comparison, publish permitted aggregates and reconcile the contract.

[Integrated release replay](../../../benchmarks/local-index/snapshot-reset.md#does-ordinary-preparation-keep-writing-after-reset) passed at `e4385e75`. Retain the explicit guard. Keep 2.6 and 2.8 open for background publication, fairness and automatic cleanup.

## Background reset replay

[Integrated results and decision](../../../benchmarks/local-index/snapshot-reset.md#does-background-refill-stop-after-reset) for #832.

The coordinator owns release evidence for `stop-obsolete-warmup` under 2.6 and 2.8. The [explicit guard](../../../benchmarks/local-index/snapshot-reset.md#does-ordinary-preparation-keep-writing-after-reset) does not stop work already queued by search. On `5879da97` two stopped workers added 318 obsolete declaration rows each after reset. Four measurable lexical runs added 325–329 each. One additional lexical count was unavailable while stopped. These were wasted writes with correct responses.

- [x] Before submission, test both worker modes deterministically. Include declaration overflow and tail, a partial lexical group, unchanged and sibling generations, unavailable evidence and a reset before the first write. Verify no retries revive discarded work. In a separate build directory, disabling the guard must fail a regression.
- [x] Before verification, use locked base and candidate releases on three linked Frontend Lab roots. Prepare all three and warm the shared lexical store for lexical trials. Reset one checkout. Request slideDelta through a fresh MCP search in declarations or default mode. After delivery and the first committed records, suspend that process, confirm suspension, reset again and count rows while stopped. Resume and close. Require at most 16 further rows per observed target reset and two readable target histories per mode. Preserve unreadable attempts. Reset a sibling instead as a negative control and require continued refill. Verify untouched inventory counters, fresh and warm restarts and exact ordinary answers and spans. Check three and six agents after recovery.
- [x] Compare cold and warm searches through shutdown and first delivery on Frontend Lab and eShop in both modes. Use slideDelta and GetItemsByIds respectively. Run six pairs per cell in AB BA BA AB AB BA order with new private storage per arm. Require equivalent current answers and spans. Reject paired median increases above both 10% and 20 ms per cell and metric. Record hashes, commands, mutation and results in ignored `target/obsolete-warmup/results.md`. Bind the exact release receipt. After integration verify tree identity and repeat both comparisons on the merged build. Publish permitted aggregates, record the retain or revise decision and reconcile the contract.
