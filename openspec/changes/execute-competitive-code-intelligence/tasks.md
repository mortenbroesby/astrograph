## 1. Reconcile and prioritize

- [x] 1.1 Read complete strategic intake, linked implementation and reports, four prior reviews and matched comparison; establish current main, architecture, active handoffs, dependencies, hold decisions and execution ownership.
- [x] 1.2 Reconcile the existing roadmap, ranked backlog and feature inventory. Preserve completed work and historical experiments, consolidate duplicate planned work, link measurable acceptance and dependencies to the next eligible contract.

[Reconciled intake and capability evidence](../../../engineering/backlog/458.md) · [Queue and roadmap review](https://github.com/mortenbroesby/astrograph/pull/460)

## 2. Find the real callers before changing a function

As a developer changing a JS or TS function, I can select its declaration and inspect the call sites I might break.

- [x] 2.1 Find the two labelled Express calls through the public operation. Verify both excerpts against the source bytes and exclude same-name properties. Check direct calls and supported immutable and imported aliases on the independent original and edited JS/TS fixtures. [Implementation and matched results](https://github.com/mortenbroesby/astrograph/pull/468) · [Mapped parameter regression](https://github.com/mortenbroesby/astrograph/pull/476)
- [x] 2.2 Verify the bounded scan reports partial coverage, preserves exact identities for retained calls and recovers on the next ordinary request. Check cross-file budget use with small fixtures. [Caller implementation and boundary tests](../../../src/call_hierarchy.rs)
- [x] 2.3 After independent review, CI and merge, install or launch the locally built merged binary through the Codex launcher. Invoke the caller operation, verify its source coordinates, redirect the call, and observe the old edge disappear in the same server. [Merged-revision smoke](https://github.com/mortenbroesby/astrograph/pull/476#issuecomment-7444970355)

## 3. Explain what pressing Restart does

As a developer investigating Restart, I can follow the button to its handler, receiver and active hook return and cite each material step.

- [x] 3.1 Locate the observable gap between evidence delivery and the answer. In both edited Restart sessions the combined tools supplied the missing connections, but each answer cited only three of six facts. Ordinary Codex cited all five original Bass facts. [Per-fact diagnosis](https://github.com/mortenbroesby/astrograph/pull/462)
- [x] 3.2 Pair adjacent controls with their own receivers, verify the new endpoint after an import edit in the same server, and withhold ambiguous relationships. [Implementation and replay](https://github.com/mortenbroesby/astrograph/pull/478)
- [ ] 3.3 Verify the actual ordinary-agent answer against all six Restart facts on original and edited source and retain Bass as a control. Record missing citations separately from missing tool evidence. Freeze fresh held-out questions before promoting the change. [Agent acceptance](../trace-frontend-behavior/tasks.md#33-complete-the-developer-journey-in-ordinary-codex)
- [x] Give the existing verified handler a complete static control citation without requesting more source. [Control citation tasks](../archive/2026-12-10-cite-verified-static-controls/tasks.md)

- [x] 3.4 Preserve the verified binding and exact return citation at a 4,000-byte budget. Original and edited Restart replies were 826 and 871 bytes in the real public MCP replay. Replaying a shifted return failed. [Implementation and independent review](https://github.com/mortenbroesby/astrograph/pull/495) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47587974587)

- [x] 3.5 Independently grade the three ordinary acceptance runs. Both Restart answers cited two of six facts. Bass cited four of five. Exact tool outputs supplied eight of the nine uncited facts. [Merged report](https://github.com/mortenbroesby/astrograph/pull/497)
- [x] 3.6 Return one verified handler-to-return connection in the range read used by both Restart sessions. Original and retargeted imports passed independent and exact merged-tree replay through both adapters and installed Codex. [Product implementation](https://github.com/mortenbroesby/astrograph/pull/499) · [Archived tasks](../archive/2026-12-06-read-source-restart-connection/tasks.md)
- [x] 3.7 Run the existing three-case ordinary acceptance after the merged range change. Both Restart sessions selected broad ranges with multiple handlers and received zero connections. The exact citation check credited 2/6, 0/6 and 4/5 across the three attempts. [Merged outcome](https://github.com/mortenbroesby/astrograph/pull/501)
- [x] 3.8 The broader reads preserve their own verified connections in 3,812 and 2,990 MCP bytes on original and edited source. The merged-tree CLI and installed Codex replays passed. [Product implementation](https://github.com/mortenbroesby/astrograph/pull/503) · [Archived tasks](../archive/2026-12-06-preserve-multiple-handler-connections/tasks.md)
- [x] 3.9 Grade the ordinary multi-handler follow-up. Both Restart answers missed exact citations despite source delivery. Bass achieved 5/5. The edited Restart tool result carried the verified active hook return. [Merged result](https://github.com/mortenbroesby/astrograph/pull/514)
- [x] 3.10 Return actionable retry coordinates for the rejected range reads and verify each suggested request against exact current source. [Range recovery tasks](../archive/2026-12-06-guide-source-range-retry/tasks.md)

- [x] 3.11 Reproduce the response-encoding gap under the same byte budget. The maximum prefix for the retargeted Restart read ends at line 109 in MCP and 116 in CLI. [Pinned cases](../archive/2026-12-06-guide-serialized-source-range-retry/cases.json)
- [x] 3.12 Return the correct adapter's retry prefix and prove the suggested read returns exact current source. [Serialized range retry tasks](../archive/2026-12-06-guide-serialized-source-range-retry/tasks.md)

- [x] 3.13 Reproduce the missing link from the returned member to `command` on both Restart checkouts. The existing hierarchy verifies `release` after lookup of the active command. [Pinned cases](../archive/2026-12-06-resolve-handler-returned-member/cases.json)
- [x] 3.14 Return the verified member declaration and follow the release edge using exact current source. The merged replay preserved existing range evidence at its previous budget. [Returned member proof](../archive/2026-12-06-resolve-handler-returned-member/tasks.md)
- [x] 3.15 Continue from the exact selected declaration when a same-name function shares the file. Reject stale or inexact declaration evidence and preserve existing name-only calls. [Exact hierarchy selection proof](../archive/2026-12-06-select-exact-callee-declaration/tasks.md)
- [x] 3.16 Show exact citations for the verified Restart relationship without losing earlier evidence at its budget. [Merged proof](../archive/2026-12-06-render-verified-handler-citations/tasks.md)
- [x] 3.17 Check the three ordinary acceptance slots against the merged citation labels. Original Restart verified 3/6 and Bass 4/5. Edited Restart exact coverage remains unresolved. All required source reached the agents. The journey in 3.3 stays open. [Merged acceptance #533](https://github.com/mortenbroesby/astrograph/pull/533)

- [x] Use the exact handler member returned by CLI source reading to discover its verified direct call and held-input helper on both Restart checkouts. [Merged replay](../archive/2026-12-10-expose-verified-cli-callees/tasks.md)
- [x] Continue from the verified helper when a different scope declares the same name, and preserve the existing evidence at the same response limit. [Merged replay](../archive/2026-12-10-continue-from-verified-callee-destination/tasks.md)
- [x] Follow the active Restart command and held-input release with the optional canvas focus call still present. [Merged replay](../archive/2026-12-10-retain-exact-handler-member-with-optional-focus/tasks.md)

- [x] Consolidate Tree-sitter parsing and evidence assembly for TypeScript, JavaScript and plain text. [Installed frontend and .NET workflows](../archive/2026-12-15-consolidate-tree-sitter-analysis/comparison.md#current-source-qualification-for-746).

## 4. Read the implementation in a bounded excerpt

As a developer investigating an unfamiliar handler, I can see its implementation and return in the relevant file’s excerpt.

- [x] 4.1 Document the missing FastAPI handler and the explicit assignment lost by the earlier declaration-based experiment. The implementation contract has independent source labels for both. [Approved scope](https://github.com/mortenbroesby/astrograph/pull/466)
- [x] 4.2 In [#482](https://github.com/mortenbroesby/astrograph/pull/482), the pinned FastAPI replay recovered the handler at lines 20–26 and preserved the assignment at line 1031. Both adapters agreed at the original 4,500-byte budget with unchanged file order. [Hosted Rust replay](https://github.com/mortenbroesby/astrograph/actions/runs/47574555864/job/145844786939)
- [x] 4.3 Verified exact UTF-8/CRLF bytes through both adapters before and after a line insertion, preserving the original in the second linked worktree. [Public worktree regressions](https://github.com/mortenbroesby/astrograph/pull/482)
- [x] 4.4 Replaced manual Python boundary checks with Tree-sitter. The predecessor missed the handler after a docstring and the new implementation recovered it while preserving the template and cross-function counterexamples. [Verified implementation](https://github.com/mortenbroesby/astrograph/pull/482)
- [x] 4.5 Use clap for the documented CLI commands and typed arguments. [Implementation and independent review](https://github.com/mortenbroesby/astrograph/pull/486) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47581046480)
- [x] 4.6 [Read a known path and range directly](../archive/2026-12-06-read-bounded-source-range/tasks.md) through CLI and MCP. Verified Rust and Python source bytes across linked worktrees and edits, bounded failures, and the edited source through installed Codex. A shifted byte offset failed the regression. [Implementation and independent review](https://github.com/mortenbroesby/astrograph/pull/486) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47581046480)
- [ ] 4.7 Check held-out expression, declaration and bounded-body questions before broadening the excerpt policy. [TypeScript excerpt delivery](../archive/2026-12-13-complete-typescript-excerpt-evidence/tasks.md) tracks the first frontend cases and fixed bounds.
- [x] Complete the independently labelled overlapping Python branch within its original evidence limit. [Excerpt delivery tasks](../archive/2026-12-10-complete-bounded-conditional-evidence/tasks.md)

- [x] 4.8 Freeze seven source-labelled cases. Reproduce the four correct-file misses and confirm that the labelled FastAPI condition fits the original response budget. [Baseline cases](../archive/2026-12-06-select-complete-search-evidence/cases.json)
- [x] 4.9 Recover the FastAPI condition and additional held-out evidence under the same limits and file order. Verify existing literal, test and source-freshness controls. [Excerpt selection story](../archive/2026-12-06-select-complete-search-evidence/tasks.md)

- [x] 4.10 Recover the assertions for the held-out async migration test and verify the neighboring-test control. [Assertion evidence tasks](../archive/2026-12-07-select-test-assertion-evidence/tasks.md)

- [x] List direct importers of verified workspace exports before and after a manifest edit. [Delivery tasks](../archive/2026-12-10-find-verified-workspace-module-importers/tasks.md)

- [x] Find verified workspace symbol uses after an export target moves. [Delivery tasks](../archive/2026-12-10-find-verified-workspace-symbol-references/tasks.md)

- [x] Find verified direct and upstream callers of a workspace export before and after a manifest edit. [Merged replay](../archive/2026-12-10-find-verified-workspace-call-impact/tasks.md)

## 5. Maintain permanent comparative evidence

- [ ] 5.1 After scoped implementation, extend the existing four-arm agent qualification and component benchmarks; pin provenance, settings, repetitions, order, held-out source, original/edited state and skill/context costs.
- [ ] 5.2 Publish retrieval, resource, grounded-answer and coding outcomes; retain failures, unknowns and honest all-attempt cost denominators. Compare per-task quality and cost at matched quality before claiming superiority.
- [ ] 5.3 Measure first-pass delivery and worker costs prospectively across all approved claims. Record and test remedies through the existing friction workflow.
- [ ] 5.4 After each integrated slice reconcile current main and active owners, report remaining competitive gaps and immediately execute the next eligible contract while authorization remains. Keep open items visible through handoffs.

## 6. Look up a declaration in a known file

As a developer who knows a declaration name and its file, I can retrieve its exact current source through CLI or MCP and see ambiguity explicitly.

- [x] 6.1 Find a declaration by literal checkout-relative path and exact case-sensitive name through CLI and MCP. The existing TypeScript declaration extractor defines supported forms. [Implementation and independent review](https://github.com/mortenbroesby/astrograph/pull/489) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47582856008)
- [x] 6.2 Verify the literal `[id].ts` path selects its own declaration when `i.ts` contains the same name. The wrong-file product mutation failed the source oracle. Both adapters distinguished missing, unresolved and ambiguous results. [Implementation and independent review](https://github.com/mortenbroesby/astrograph/pull/489) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47582856008)
- [x] 6.3 Verify exact UTF-8 bytes and coordinates after a move and rename, isolation in linked worktrees, and bounded output for long or numerous results. [Implementation and independent review](https://github.com/mortenbroesby/astrograph/pull/489) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47582856008)

## 7. Follow what a selected function calls

- [x] 7.1 Verify a selected function’s direct callees and exact call sites for supported local calls, aliases and relative named imports. Report unsupported and ambiguous calls without a guessed destination. [Implementation and independent review](https://github.com/mortenbroesby/astrograph/pull/493) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47585719828)
- [x] 7.2 Verify a changed import in linked checkouts and reject a wrong destination. The installed Astrograph Codex launcher discovers exact declaration lookup and replays outgoing evidence from current source. [Implementation and independent review](https://github.com/mortenbroesby/astrograph/pull/493) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47585719828)

## 8. Orient within a known source file

As a developer who knows which file matters, I can see its functions, classes and direct methods and read the chosen declaration's current source.

- [x] 8.1 Outline a known JS/TS or Python file with current names, class ownership and coordinates in bounded source order.
- [x] 8.2 Open the correct declaration from the pinned Frontend Lab and FastAPI outlines. Verify an edited checkout and reject a swapped same-name method owner.
- [x] 8.3 Verify explicit partial and unavailable results and installed Codex discovery. Record the merged result in the [capability inventory](../../../engineering/backlog/458.md#capability-assessment).

[Merged outline evidence](../archive/2026-12-06-outline-known-source-file/tasks.md)

## 9. Find verified references before changing a function

As a developer who has selected a function, I can see the supported callback, value and call sites tied to that declaration and open their exact source.

- [x] 9.1 Find the independently labelled Express callback use even though the direct caller result is empty.
- [x] 9.2 Verify a renamed relative import before and after a retarget, while an unchanged linked checkout still reports its own target.
- [x] 9.3 Check bounded output, unsupported inputs, frozen stdio discovery and installed Codex follow-up. Record verified coverage in the capability inventory.

[Merged reference evidence](../archive/2026-12-06-find-verified-symbol-references/tasks.md)

## 10. Follow a verified path between two functions

As a developer who knows two function identities, I can request the call path and inspect the exact current evidence for each hop.

- [x] 10.1 Open the existing two-hop pilot route in one bounded path request.
- [x] 10.2 Verify a cycle, shifted source and a retargeted import that points to a byte-identical peer.
- [x] 10.3 Confirm incomplete results on depth and byte bounds, preserve existing tool behavior, and record installed client and merged-tree evidence.

[Call-path tasks](../archive/2026-12-06-trace-verified-call-path/tasks.md)

## 11. Find callers affected by a change

As a developer who knows which function I will change, I can discover its upstream callers and inspect the exact route behind each result.

- [x] 11.1 Reuse the pinned edit-chain and independently label the direct and second-hop callers.
- [x] 11.2 Deliver equivalent CLI and MCP results, exact current call evidence, and explicit coverage under the request bounds.
- [x] 11.3 Verify the edited checkout, name collisions, cycles, installed Codex, and merged product replay.

[Call-impact tasks](../archive/2026-12-06-find-bounded-call-impact/tasks.md)

## 12. Find a declaration before I know the filename

As a developer investigating a subsystem, I can browse its current declarations, distinguish same-name definitions, and open the one I need.

- [x] 12.1 Reproduce the current directory gap while both underlying JS/TS and Python file outlines succeed.
- [x] 12.2 Browse a literal directory or the checkout root and open its selected declaration through CLI and MCP.
- [x] 12.3 Verify exact coordinates, partial coverage, linked checkout isolation and installed Codex navigation.

[Directory outline tasks](../archive/2026-12-06-outline-source-directory/tasks.md)

## 13. Find a symbol by name before I know the filename

As a developer who knows an exact symbol name, I can choose between definitions across the checkout and open the correct current source.

- [x] 13.1 Verify the TypeScript MCP baseline and reproduce silent omission when a second match exceeds the requested limit.
- [x] 13.2 Make exact TypeScript symbol search available through CLI and MCP and expose omitted matches. The merged replay checked exact source, byte limits, linked edits and installed Codex. [Merged proof](../archive/2026-12-06-checkout-symbol-search/tasks.md)
- [x] 13.3 Extend exact symbol discovery and retrieval to the existing Python outline scope. The merged replay checked both owners, bounded ambiguity, cache modes, linked edits and installed Codex. [Merged Python proof](../archive/2026-12-06-python-symbol-search/tasks.md)
- [x] 13.4 Share the declaration extraction used by symbol lookup and outlines. Verify identical source and current checkout results. [Merged extraction and verifier evidence](https://github.com/mortenbroesby/astrograph/pull/542)

## 14. Find a symbol from a partial name

As a developer who knows roughly what a function is called, I can find its declaration and open the correct current definition.

- [x] Reproduce the gap. CLI and MCP find `createInvoiceExporter` and `create_invoice_exporter` by exact spelling and return no declarations for `invoice exporter` or `InvoiceExporter`.
- [x] Define a bounded contract with source labels, same-name and near-match controls, stable tie ordering, and exact-name behavior as a control. [Ranked symbol tasks](../archive/2026-12-07-rank-symbol-names/tasks.md)
- [x] Rank names within the existing TypeScript and Python declaration coverage and return the selected source through CLI and MCP. [#577](https://github.com/mortenbroesby/astrograph/pull/577)
- [x] Verify owner identity, bounded responses and linked edits, then repeat the exact source check after integration. [Merged replay](../archive/2026-12-07-rank-symbol-names/tasks.md)

## 15. Reuse unchanged declarations across sessions

As a developer who restarts an agent or edits one checkout, I can reuse declaration work without giving up exact source.

- [x] Reproduce the difference. A fresh second CLI process reuses the labelled TypeScript record and reparses the unchanged Python method. The cold and warm attempts returned identical source.
- [x] Reuse Python declarations through the shared cache and verify exact and ranked search, restart and current bytes after edits. [Merged replay](../archive/2026-12-07-reuse-python-declaration-cache/tasks.md)

## 16. Orient in an unfamiliar checkout

As a developer who opens an unfamiliar checkout, I can see its root files and source directories before selecting a narrow outline.

- [x] Reproduce the gap. The root CLI and MCP declaration outlines list only the Python and TypeScript definitions in the mixed checkout. The root manifest, README and Rust subtree have no layout rows. [Baseline](../archive/2026-12-07-outline-repository-layout/baseline.json)
- [x] Expose the layout view in CLI and MCP with exact paths, descendant counts and explicit partial coverage. [Merged replay](../archive/2026-12-07-outline-repository-layout/tasks.md)

## 17. Find direct module importers before editing a file

As a developer who knows which module to edit, I can identify the files that import it before deciding which consumers to inspect.

- [x] Reproduce the gap. Both adapters can follow a known named import, but a function reference query returns only the named function use. It misses the other module importer with an unused binding. [Baseline](../archive/2026-12-07-find-verified-module-importers/baseline.json)
- [x] Find direct importers, including an unused binding, with exact current source. [Merged replay](../archive/2026-12-07-find-verified-module-importers/tasks.md)

## 18. See which links a local edit changed

As a developer who edits a known call chain, I can see the added, removed and redirected links with source from both versions.

- [x] Reproduce the gap. Current call paths verify each original and edited snapshot. Clients still need to compare their verified connections to identify the change. [Baseline](../archive/2026-12-07-compare-verified-call-chain/baseline.json)
- [x] Compare a verified call chain between committed HEAD and live source. [Merged replay](../archive/2026-12-07-compare-verified-call-chain/tasks.md)

## 19. Find changed named implementations after a local edit

As a developer who edits Python or TypeScript, I can see which named implementations changed and inspect exact evidence from each version.

- [x] Reproduce the gap. Current adapters return exact symbol evidence per snapshot. A developer must compare separate searches to tell which named implementations changed. [Baseline](../archive/2026-12-07-compare-changed-symbols/baseline.json)
- [x] Find changed Python and TypeScript functions and supported methods after a local edit. [Merged replay](../archive/2026-12-07-compare-changed-symbols/tasks.md)

## 20. Follow a verified function through an explicit re-export

As a developer following a named function, I can inspect its current implementation even when an intermediate module exports it under another name.

- [x] Reproduce the gap. A direct named import resolves to its exact implementation. An otherwise equivalent call through one explicit relative named re-export stays unresolved in both linked checkouts. [Baseline](../archive/2026-12-07-follow-explicit-named-reexports/baseline.json)
- [x] Follow a verified named function through one explicit relative re-export. [Merged replay](../archive/2026-12-07-follow-explicit-named-reexports/tasks.md)

## 21. Follow a verified named call across a local workspace package export

As a developer changing shared code, I can verify which implementation an installed workspace package exposes before making a patch.

- [x] Reproduce the gap. The relative control resolves, but a real installed workspace package subpath remains unresolved in Astrograph. Editing its export selects a different implementation in Node, and fixing the stale target leaves the executable test failing. [Baseline](../archive/2026-12-07-verify-local-workspace-package-export/baseline.json)
- [x] Follow a verified named call across one installed local workspace package export. [Workspace export tasks](../archive/2026-12-07-verify-local-workspace-package-export/tasks.md)

## 22. Prepare a local declaration index before searching

As a developer starting an investigation, I can prepare reusable local declaration records and tell whether source or storage limits left work unprepared.

- [x] Reproduce the gap. A fresh process reuses both prepared records, but only after a search has populated them. [Baseline](../archive/2026-12-07-prepare-local-declaration-index/baseline.json)
- [x] Prepare one local declaration index explicitly and verify that fresh CLI and MCP searches reuse current records. [Delivery tasks](../archive/2026-12-07-prepare-local-declaration-index/tasks.md)

## Controlled coding outcomes

- [x] Run `compare-agent-store-fix` on six fresh, separately exported Zustand workspaces. Replace the unique `if (!Object.is(nextState, state))` guard with `if (nextState !== state)` in `src/vanilla.ts` at revision `0ea8be27db13019819fc1c0492e5b672dd7b6f4b`. This public, seeded regression is a calibration task. Use independently labelled, previously unseen tasks for generalisation.
- [x] Use the same user request in all six slots. “Fix the vanilla store's numeric update notifications. Repeating NaN should leave subscribers quiet, and switching between positive and negative zero should notify them. Preserve ordinary subscriptions, unsubscription, and object updates. Make and verify the change.”
- [ ] Run native, optional Astrograph MCP, optional jCodeMunch MCP, then reverse the order. Use Codex with gpt-6.2-sol at medium effort and the same five-minute cap per slot. Provide shell and editing in every arm. Use the same checked client build, package sources and local-only repository access. Do not instruct the agent to invoke a particular tool. Record setup/index time separately and charge it once per arm. Keep failed launches and timeouts in the totals.
- [x] Grade final checkout contents with independent Node assertions for repeated NaN, both directions of signed zero, ordinary changed and unchanged values, previous value delivery, unsubscription and object merge/replace. Accept behaviorally equivalent patches and reject modifications outside the intended product surface. Audit for access to hidden outcome checks. Report exact task success, patch/regression results, exploration, available payload and usage counters, elapsed time, retries and interventions. Count all incurred costs. Mark unavailable measurements explicitly.
- [ ] Use the observed break in the journey to select the next product experiment. Validate natural cross-tool continuation and source identity after edits on an independently labelled second repository before claiming transfer. Expand to refactoring and dependency edits and a workspace package boundary. Preserve prior evidence and the existing Restart/Bass denominators.

The original comparison stopped with the matched-settings criterion unverified. Historical effective skill inventories were unavailable. The [qualification record](https://github.com/mortenbroesby/astrograph/pull/553#issuecomment-7466148454) distinguishes post-hoc checks from the twelve recorded outcomes. The [merged grader and observations](../../../benchmarks/store-fix/README.md) are retained as an unqualified calibration. Fresh per-slot setup was charged each time it occurred.
