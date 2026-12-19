# Engineering backlog and handoff

Use the [roadmap](../specs/roadmap.md) for product order and the [task queue](tasks.json) for approved execution. Look up retired contracts in the [archive](tasks.archive.json) using the [retirement guide](controller.md#retire-task-contracts). Each ranked record groups verifiable increments. Check a box when its evidence lands and link the PR, test or report. Keep delivery evidence in the repository record. An unchecked item can be planned or blocked.

## Intake and triage

GitHub Issues is the inbox. Use the [issue template](../.github/ISSUE_TEMPLATE/intake.md) for new reports. Leave new reports open until there is capacity to triage them. At triage, copy the [backlog template](backlog/TEMPLATE.md) into this folder’s backlog directory, name it after the intake number, and merge a record that captures the problem, acceptance criteria, outstanding work, dependencies, evidence and priority. For a duplicate, link the existing record and add any new criteria there. Link the merged record from the issue and close the intake as transferred. Keep outstanding work unchecked until delivery evidence lands.

## Priority index

P0 is the highest priority. Read top to bottom within a tier. Issue titles retain their historical priorities. The current order follows the [agent effectiveness roadmap](../specs/roadmap.md#priorities-for-agent-effectiveness).

- **P0.** Qualify complete agent outcomes on current source. Validate the full request first, then qualify the workspace repair. Keep Restart and Bass as controls.
- **P1.** Improve evidence selection and the connections between retrieval operations. Verify each product change before attributing agent gains to it.
- **P2.** Advance supporting work when a higher-priority journey needs it.
- **P3.** Revisit engineering decisions when a concrete integration needs evidence.
- **P4.** Reconsider parked work when a measured limitation or owner decision justifies it.

### How agents select work

1. Read the [roadmap](../specs/roadmap.md) and this index. Finish active claims first. An owner hold pauses new claims across every tier.
2. Follow the row to its standing spec or OpenSpec change and the named contract in [tasks.json](tasks.json). Check approval, dependencies and the [controller ledger](controller.md#coordinate-linked-worktrees).
3. Use the trusted controller’s `next --base SHA --task ID` to check the chosen contract. Queue order alone does not establish priority or eligibility. A recorded merge can still need claim reconciliation.
4. Record what unlocks a blocked row. Seek review to admit a planned contract. After integration, update the backlog record and OpenSpec checklist, then reassess the order.

| Priority | Backlog record | Decision or deliverable | Queue contract or gate | Specification or change |
| --- | --- | --- | --- | --- |
| P0 | [#225](backlog/225.md) · [#458](backlog/458.md) | Verify the actual launch for each matched treatment before scoring | [Native loopback #684](../openspec/changes/archive/2026-12-13-verify-complete-benchmark-request/tasks.md) passed with fallback model metadata. Effective provider settings, isolation and pre-reservation checks remain open for every scored adapter. | [Request requirements](../openspec/specs/benchmark-entrypoint/spec.md#requirement-observe-the-complete-first-request-before-inference) |
| P0 | [#225](backlog/225.md) · [#458](backlog/458.md) | Test a coding change that crosses a real package export and a live edit | [Local workspace fixture](../openspec/changes/archive/2026-12-07-verify-local-workspace-package-export/baseline.json) freezes the executable positive and stale-target negative. [Installed replay for #656](../openspec/changes/archive/2026-12-12-compare-workspace-package-export-retarget/tasks.md). [Offline grading controls #689](../openspec/changes/archive/2026-12-13-qualify-workspace-repair-controls/tasks.md) passed. [Four launches verified](../openspec/changes/archive/2026-12-13-verify-workspace-agent-offers/tasks.md). [Pilot #699](../benchmarks/workspace-repair/pilot/README.md) stopped at the first provider request. [Offline checks](../openspec/changes/archive/2026-12-13-verify-workspace-provider-envelope/tasks.md) leave live attribution unverified for three treatments. Actual repairs, sibling behavior and edited citations remain unmeasured. | [Coding calibration](https://github.com/mortenbroesby/astrograph/pull/553#issuecomment-7466148454) |
| P0 | [#225](backlog/225.md) · [#458](backlog/458.md) | Verify exact ordinary Restart citations on original and retargeted checkouts and retain Bass as the control | `check-ordinary-restart-after-exact-focus` stopped observations retained in [closed #616](https://github.com/mortenbroesby/astrograph/pull/616). Pre-dispatch tool-offer freeze incomplete. | [Ordinary acceptance](../openspec/specs/ordinary-restart-acceptance/spec.md) |
| P1 | [#962](backlog/962.md) | Find Rust declarations in inline modules | `discover-rust-inline-modules` | [Change](../openspec/changes/discover-rust-inline-modules/tasks.md) |
| P1 | [#174](backlog/174.md#feature-set-parity) · [#458](backlog/458.md) | Qualify a smaller default agent tool surface in an ordinary Node or TypeScript investigation | The direct-profile trial stopped at client prompt isolation. A fresh qualification must pass a full-request preflight before dispatch | [Stopped result](../openspec/changes/archive/2026-12-13-qualify-focused-typescript-tool-offer/tasks.md) |
| P1 | [#225](backlog/225.md) · [#458](backlog/458.md) | Reassess how exact retrieval exposes verified relationships and their source | Named JSX extension deferred in [closed #618](https://github.com/mortenbroesby/astrograph/pull/618) | [Retrieval boundaries](../openspec/changes/archive/2026-12-15-consolidate-tree-sitter-analysis/design.md#2-retrieval-and-relationships) |
| Deferred | [#174](backlog/174.md#feature-set-parity) · [#458](backlog/458.md) | Direct C# interface implementations | [Closed #668](https://github.com/mortenbroesby/astrograph/pull/668) preserves the prepared-project candidate and evidence. Revisit when a concrete relationship workflow warrants the capability. | [OpenSpec](../openspec/changes/serve-prepared-csharp-implementations/tasks.md) |
| P1 | [#225](backlog/225.md) | Compare shell, MCP, CLI and jCodeMunch on matched developer journeys and held-out tasks | Extend the existing benchmark after per-arm preflight and independent grading | [Qualification protocol](../specs/implementation/benchmarks.md#permanent-competitive-qualification) |
| P1 | [#230](backlog/230.md) | Verify portable source identity and private cache behavior | `portable-source-cache` | [Design](../specs/architecture/README.md) |
| P2 | [#231](backlog/231.md) | Compare binding infrastructure before expanding supported syntax | `binding-infrastructure-trial` | [Design](../openspec/changes/verify-local-import-step/design.md) |
| P2 | [#245](backlog/245.md) | Verify checksummed Homebrew binary retrieval and rollback on both Mac architectures | Public tap and release decisions remain with the owner | [Design](../specs/implementation/native-distribution.md) |
| P2 | [#239](backlog/239.md) | Use the grounded comparison and reporting gates on a measured Astrograph change | Record the resulting keep or revert decision | [Design](../openspec/changes/report-grounded-agent-studies/design.md) |
| P2 | [#238](backlog/238.md) | Separate cold, warm and edited-checkout work at matched source quality | Select the next measurement from the verified repeat-query baseline | [Performance roadmap](backlog/238.md#performance-measurement-roadmap) |
| P2 | [#414](backlog/414.md) · [#458](backlog/458.md) | Measure first-pass delivery, retries, interventions and worker costs across subsequent approved claims | Extend the existing prospective evaluation beyond its first cohort | [Delivery evaluation](../docs/agent-workflow.md#set-up-delivery-evaluation) |
| P3 | [#233](backlog/233.md) | Review dependency selection before adopting new crates | `rust-dependency-gates` | [Design](../openspec/changes/evaluate-retrieval-crates/design.md) |
| P4 | [#237](backlog/237.md) | Use the catalogue for a concrete Astrograph measurement after the current claim resolves | `extend-offline-benchmark-catalogue` · Existing owner | [Design](../openspec/changes/extend-offline-benchmark-catalogue/design.md) |
| P4 | [#234](backlog/234.md) | Compare lexical engines after freezing the workload | `lexical-engine-comparison` | [Design](../openspec/changes/evaluate-retrieval-crates/design.md) |

### Controlled coding tasks

Retain the [Zustand repair](../benchmarks/store-fix/README.md) as a regression control. A separate local replay of the [six submitted test patches](../benchmarks/store-fix/supplemental.json) found a gap in the upstream test file. Its ten tests passed a fix that handled repeated NaN but missed signed-zero transitions. All six patched files caught that partial repair. Each rejected the original defect and accepted both correct implementations. The four sessions offered MCP made no MCP calls. This evidence supports the tests the agents wrote. The historical skill inventories are still unknown, so the comparison remains unqualified.

To reproduce the test-file check, apply each patch to the pinned seed and original `tests/vanilla/basic.test.ts` with the [existing replay](../benchmarks/store-fix/replay.py). Verify both file digests against the slot before use. In separate isolated copies run that test file against each of the [four source controls](../benchmarks/store-fix/controls.py). Include the unmodified test file for 28 runs in all. Use the [pinned Zustand configuration](https://github.com/pmndrs/zustand/blob/0ea8be27db13019819fc1c0492e5b672dd7b6f4b/vitest.config.mts) and its test setup. Run `vitest run tests/vanilla/basic.test.ts --reporter=json --no-cache --pool=threads --maxWorkers=1 --no-file-parallelism --configLoader=runner` with networking disabled. The local replay used Node 24.13.0, Vitest 3.2.4, Vite 7.1.3, esbuild 0.25.9, jsdom 26.1.0 and jest-dom 6.7.0. It reconstructed the runner dependencies and ran only this file, after the measured sessions. Keep replay time outside the original agent costs.

Start with the [installed workspace replay](../openspec/changes/archive/2026-12-12-compare-workspace-package-export-retarget/tasks.md). Independently freeze the requested repair and executable checks before revealing results. Demonstrate the defect, retarget the manifest in the live checkout, show that editing the old same-name target still fails, then require the active-target patch to pass with the sibling unchanged. Keep hidden checks outside agent access. Record tests, exact source justification, regressions and cost for every attempt under the [matched protocol](../specs/implementation/benchmarks.md#permanent-competitive-qualification). Require an independently labelled held-out repository before claiming generalisation.

### Delivered slices and stopped results

These rows preserve the evidence that informs the active priority view. A stopped trial records its result and leaves the product outcome open.

| Prior priority | Backlog record | Delivered change or recorded result | Contract and evidence | Specification or change |
| --- | --- | --- | --- | --- |
| P1 | [#964](backlog/964.md) | Discovered JS and TS class field handlers | `walk-js-callable-fields` · [#966](https://github.com/mortenbroesby/astrograph/pull/966) | [Archive](../openspec/changes/archive/2026-12-19-walk-js-callable-fields/tasks.md) |
| P1 | [#958](backlog/958.md) | Distinguished Rust trait, inherent and local declarations | `distinguish-rust-declaration-scopes` · [#960](https://github.com/mortenbroesby/astrograph/pull/960) | [Archive](../openspec/changes/archive/2026-12-19-distinguish-rust-declaration-scopes/tasks.md) |
| P1 | [#174](backlog/174.md#feature-set-parity) · [#458](backlog/458.md) | Reset one prepared checkout while keeping its sibling warm | [#666](https://github.com/mortenbroesby/astrograph/pull/666) | [Installed replay](../openspec/changes/archive/2026-12-12-reset-prepared-checkout-cache/tasks.md) |
| P1 | [#174](backlog/174.md#feature-set-parity) · [#458](backlog/458.md) | List explicitly prepared local checkouts and reopen exact current source | [#664](https://github.com/mortenbroesby/astrograph/pull/664) | [Installed replay](../openspec/changes/archive/2026-12-12-list-prepared-local-checkouts/tasks.md) |
| P1 | [#174](backlog/174.md#changed-symbols-after-an-edit) · [#458](backlog/458.md) | Compare changed named functions and verified callers across multiple files | [#658](https://github.com/mortenbroesby/astrograph/pull/658) | [Delivery replay](../openspec/changes/archive/2026-12-12-compare-multi-file-change-impact/tasks.md) |
| P1 | [#174](backlog/174.md#installed-local-workspace-package-exports) · [#458](backlog/458.md) | Find actual symbol uses through a verified local workspace export | `find-verified-workspace-symbol-references` · [#603](https://github.com/mortenbroesby/astrograph/pull/603) | [Delivery tasks](../openspec/changes/archive/2026-12-10-find-verified-workspace-symbol-references/tasks.md) |
| P1 | [#174](backlog/174.md#installed-local-workspace-package-exports) · [#458](backlog/458.md) | Find direct importers of a verified local workspace export | `ship-verified-workspace-module-importers` · [#600](https://github.com/mortenbroesby/astrograph/pull/600) | [Delivery tasks](../openspec/changes/archive/2026-12-10-find-verified-workspace-module-importers/tasks.md) |
| P1 | [#458](backlog/458.md) | Complete a bounded conditional action in the selected Python file | `complete-bounded-conditional-evidence` · [#598](https://github.com/mortenbroesby/astrograph/pull/598) | [Excerpt delivery tasks](../openspec/changes/archive/2026-12-10-complete-bounded-conditional-evidence/tasks.md) |
| P0 | [#458](backlog/458.md) | Cite the static control and its verified handler together | `ship-static-control-citations` · [#595](https://github.com/mortenbroesby/astrograph/pull/595) | [Control citation tasks](../openspec/changes/archive/2026-12-10-cite-verified-static-controls/tasks.md) |
| P1 | [#238](backlog/238.md#index-and-cache-lifecycle-epic) · [#458](backlog/458.md) | Prepare current local declaration records before searching | `prepare-local-declaration-index` · [#593](https://github.com/mortenbroesby/astrograph/pull/593) | [Preparation tasks](../openspec/changes/archive/2026-12-07-prepare-local-declaration-index/tasks.md) |
| P0 | [#174](backlog/174.md#installed-local-workspace-package-exports) · [#225](backlog/225.md) · [#458](backlog/458.md) | Follow a verified named call across one installed local workspace package export. | `verify-local-workspace-package-export` · [#591](https://github.com/mortenbroesby/astrograph/pull/591) | [Workspace export tasks](../openspec/changes/archive/2026-12-07-verify-local-workspace-package-export/tasks.md) |
| P1 | [#174](backlog/174.md#explicit-named-re-exports) · [#458](backlog/458.md) | Follow a verified named function through one explicit relative re-export. | `follow-explicit-named-reexports` · [#589](https://github.com/mortenbroesby/astrograph/pull/589) | [Merged named re-export replay](../openspec/changes/archive/2026-12-07-follow-explicit-named-reexports/tasks.md) |
| P1 | [#174](backlog/174.md#changed-symbols-after-an-edit) · [#458](backlog/458.md) | Find changed Python and TypeScript functions and supported methods after a local edit. | `compare-changed-symbols` · [#587](https://github.com/mortenbroesby/astrograph/pull/587) | [Merged changed-symbol replay](../openspec/changes/archive/2026-12-07-compare-changed-symbols/tasks.md) |
| P1 | [#174](backlog/174.md#call-chain-changes-after-an-edit) · [#458](backlog/458.md) | Compare a verified call chain between committed HEAD and live source. | `compare-verified-call-chain` · [#585](https://github.com/mortenbroesby/astrograph/pull/585) | [Merged call-chain replay](../openspec/changes/archive/2026-12-07-compare-verified-call-chain/tasks.md) |
| P1 | [#174](backlog/174.md#feature-set-parity) · [#458](backlog/458.md) | Find verified direct module importers | `find-verified-module-importers` · [#583](https://github.com/mortenbroesby/astrograph/pull/583) | [Merged importer replay](../openspec/changes/archive/2026-12-07-find-verified-module-importers/tasks.md) |
| P1 | [#174](backlog/174.md#feature-set-parity) · [#458](backlog/458.md) | Show live root files and subtrees | `outline-repository-layout` · [#581](https://github.com/mortenbroesby/astrograph/pull/581) | [Merged layout replay](../openspec/changes/archive/2026-12-07-outline-repository-layout/tasks.md) |
| P1 | [#238](backlog/238.md#index-and-cache-lifecycle-epic) · [#458](backlog/458.md) | Reuse unchanged Python declarations through the shared cache | `reuse-python-declaration-cache` · [#579](https://github.com/mortenbroesby/astrograph/pull/579) | [Merged cache replay](../openspec/changes/archive/2026-12-07-reuse-python-declaration-cache/tasks.md) |
| P1 | [#174](backlog/174.md#feature-set-parity) · [#458](backlog/458.md) | Find a symbol from a partial name and reopen its current evidence | `rank-symbol-names-stdio` · [#577](https://github.com/mortenbroesby/astrograph/pull/577) | [Merged ranked symbol proof](../openspec/changes/archive/2026-12-07-rank-symbol-names/tasks.md) |
| P0 | [#225](backlog/225.md) | Stopped matched comparison because historical skill inventories are unavailable | `compare-agent-store-fix` · [#553](https://github.com/mortenbroesby/astrograph/pull/553) | [Unverified matching criterion](https://github.com/mortenbroesby/astrograph/pull/553#issuecomment-7466148454) |
| P0 | [#174](backlog/174.md#direct-caller-traversal) | Find verified direct callers in supported JS/TS source | `bound-caller-import-directory-work` integrated in [#476](https://github.com/mortenbroesby/astrograph/pull/476) | [Caller story and proof](../openspec/changes/execute-competitive-code-intelligence/tasks.md#2-find-the-real-callers-before-changing-a-function) |
| P0 | [#225](backlog/225.md) | Verified per-control receiver selection; ordinary answer qualification remains open | `pair-control-use-with-handler` · [#478](https://github.com/mortenbroesby/astrograph/pull/478) | [Restart story](../openspec/changes/execute-competitive-code-intelligence/tasks.md#3-explain-what-pressing-restart-does) |
| P0 | [#458](backlog/458.md) | Preserve the active Restart hook citation in a bounded direct import response | `preserve-bounded-import-return` integrated in [#495](https://github.com/mortenbroesby/astrograph/pull/495) | [Bounded import evidence](../openspec/changes/archive/2026-12-06-preserve-bounded-import-return/tasks.md) |
| P0 | [#458](backlog/458.md) | Record ordinary Restart citation gaps | `verify-ordinary-restart-citations` stopped in [#497](https://github.com/mortenbroesby/astrograph/pull/497) | [Ordinary Restart acceptance](../openspec/changes/archive/2026-12-06-verify-ordinary-restart-citations/tasks.md) |
| P0 | [#458](backlog/458.md) | Surface the active hook return in the range read that finds Restart | `read-source-restart-connection` integrated in [#499](https://github.com/mortenbroesby/astrograph/pull/499) | [Verified source-range connection](../openspec/changes/archive/2026-12-06-read-source-restart-connection/tasks.md) |
| P0 | [#458](backlog/458.md) | Record ordinary Restart citation and delivery gaps | `check-restart-citations-after-range-connection` stopped in [#501](https://github.com/mortenbroesby/astrograph/pull/501) | [Ordinary Restart acceptance](../openspec/specs/ordinary-restart-acceptance/spec.md) |
| P0 | [#458](backlog/458.md) | Keep independently verified connections for adjacent handlers in a source range | `preserve-multiple-handler-connections` integrated in [#503](https://github.com/mortenbroesby/astrograph/pull/503) | [Multi-handler range evidence](../openspec/changes/archive/2026-12-06-preserve-multiple-handler-connections/tasks.md) |
| P0 | [#458](backlog/458.md) | Verify ordinary Restart citations with the shipped multiple-handler source response | `check-restart-citations-with-multiple-handler-links` stopped in [#514](https://github.com/mortenbroesby/astrograph/pull/514) | [Restart story](../openspec/changes/execute-competitive-code-intelligence/tasks.md#3-explain-what-pressing-restart-does) |
| P0 | [#458](backlog/458.md) | Give an exact retry range after a rejected source read | `guide-source-range-retry` integrated in [#516](https://github.com/mortenbroesby/astrograph/pull/516) | [Range recovery tasks](../openspec/changes/archive/2026-12-06-guide-source-range-retry/tasks.md) |
| P0 | [#458](backlog/458.md) | Recover a whole-line prefix after a serialized source budget rejection | `guide-serialized-source-range-retry` integrated in [#522](https://github.com/mortenbroesby/astrograph/pull/522) | [Serialized range retry proof](../openspec/changes/archive/2026-12-06-guide-serialized-source-range-retry/tasks.md) |
| P0 | [#458](backlog/458.md) | Follow the verified Restart member into its implementation | `resolve-handler-returned-member` integrated in [#524](https://github.com/mortenbroesby/astrograph/pull/524) | [Returned member proof](../openspec/changes/archive/2026-12-06-resolve-handler-returned-member/tasks.md) |
| P0 | [#458](backlog/458.md) | Follow outgoing calls from an exact declaration when its name is ambiguous | `select-exact-callee-declaration` integrated in [#526](https://github.com/mortenbroesby/astrograph/pull/526) | [Exact hierarchy selection proof](../openspec/changes/archive/2026-12-06-select-exact-callee-declaration/tasks.md) |
| P0 | [#458](backlog/458.md) | Show exact citations for verified handler connections | `ship-verified-handler-citations` integrated in [#531](https://github.com/mortenbroesby/astrograph/pull/531) | [Citation proof](../openspec/changes/archive/2026-12-06-render-verified-handler-citations/tasks.md) |
| P0 | [#458](backlog/458.md) | Verify ordinary Restart answers after exact citation labels shipped | `check-restart-citations-after-source-labels` stopped in [Merged acceptance #533](https://github.com/mortenbroesby/astrograph/pull/533) | [Ordinary acceptance](../openspec/specs/ordinary-restart-acceptance/spec.md) |
| P0 | [#458](backlog/458.md) | Discover and cite direct callees from an exact CLI declaration | `expose-verified-cli-callees` integrated in [#607](https://github.com/mortenbroesby/astrograph/pull/607) | [Merged replay](../openspec/changes/archive/2026-12-10-expose-verified-cli-callees/tasks.md) |
| P0 | [#458](backlog/458.md) | Continue through exact callees while preserving previous evidence at existing limits | `preserve-evidence-with-callee-selection` integrated in [#611](https://github.com/mortenbroesby/astrograph/pull/611) | [Merged replay](../openspec/changes/archive/2026-12-10-continue-from-verified-callee-destination/tasks.md) |
| P0 | [#458](backlog/458.md) | Follow the verified Restart command with its optional focus call present | `retain-exact-handler-member-with-optional-focus` integrated in [#613](https://github.com/mortenbroesby/astrograph/pull/613) | [Merged replay](../openspec/changes/archive/2026-12-10-retain-exact-handler-member-with-optional-focus/tasks.md) |
| P1 | [#458](backlog/458.md) | Hosted native migration verification supported the parser cutover | `host-declaration-migration-evidence` integrated in [#545](https://github.com/mortenbroesby/astrograph/pull/545), supports [#543](https://github.com/mortenbroesby/astrograph/pull/543) | [Hosted evidence](../openspec/changes/archive/2026-12-10-host-declaration-migration-evidence/proposal.md) |
| P1 | [#458](backlog/458.md) | Open exact current declarations through shared Tree-sitter language rules | `integrate-pinned-tree-sitter-declarations` merged in [#543](https://github.com/mortenbroesby/astrograph/pull/543) | [Migration tasks](../openspec/changes/archive/2026-12-06-migrate-tree-sitter-declarations/tasks.md) |
| P1 | [#458](backlog/458.md) | Find an exact TypeScript symbol across the checkout and detect hidden duplicates | `ship-checkout-symbol-search` integrated in [#535](https://github.com/mortenbroesby/astrograph/pull/535) | [Symbol search proof](../openspec/changes/archive/2026-12-06-checkout-symbol-search/tasks.md) |
| P1 | [#458](backlog/458.md) | Find and open exact Python symbols, including same-named class methods | `deliver-python-symbol-search` integrated in [#539](https://github.com/mortenbroesby/astrograph/pull/539) | [Python symbol search proof](../openspec/changes/archive/2026-12-06-python-symbol-search/tasks.md) |
| P1 | [#458](backlog/458.md) | Outline a known JS/TS or Python file and open the correct symbol | `outline-known-source-file` integrated in [#506](https://github.com/mortenbroesby/astrograph/pull/506) | [File outline evidence](../openspec/changes/archive/2026-12-06-outline-known-source-file/tasks.md) |
| P1 | [#458](backlog/458.md) | Find verified callback and value uses of a selected function | `find-verified-symbol-references` integrated in [#508](https://github.com/mortenbroesby/astrograph/pull/508) | [Verified reference evidence](../openspec/changes/archive/2026-12-06-find-verified-symbol-references/tasks.md) |
| P1 | [#458](backlog/458.md) | Follow a bounded verified call path between selected functions | `trace-verified-call-path` integrated in [#510](https://github.com/mortenbroesby/astrograph/pull/510) | [Call-path tasks](../openspec/changes/archive/2026-12-06-trace-verified-call-path/tasks.md) |
| P1 | [#458](backlog/458.md) | Discover callers affected by a change within two verified call hops | `find-bounded-call-impact` integrated in [#512](https://github.com/mortenbroesby/astrograph/pull/512) | [Call-impact tasks](../openspec/changes/archive/2026-12-06-find-bounded-call-impact/tasks.md) |
| P1 | [#174](backlog/174.md#installed-local-workspace-package-exports) · [#458](backlog/458.md) | Trace reverse call impact through verified workspace exports | `find-verified-workspace-call-impact` integrated in [#605](https://github.com/mortenbroesby/astrograph/pull/605) | [Merged replay](../openspec/changes/archive/2026-12-10-find-verified-workspace-call-impact/tasks.md) |
| P1 | [#458](backlog/458.md) | Browse exact declarations when only a directory is known | `outline-source-directory` integrated in [#518](https://github.com/mortenbroesby/astrograph/pull/518) | [Directory outline proof](../openspec/changes/archive/2026-12-06-outline-source-directory/tasks.md) |
| P1 | [#458](backlog/458.md) | Return the relevant condition or implementation in a ranked file | `select-complete-search-evidence` integrated in [#520](https://github.com/mortenbroesby/astrograph/pull/520) | [Excerpt selection proof](../openspec/changes/archive/2026-12-06-select-complete-search-evidence/tasks.md) |
| P1 | [#458](backlog/458.md) | Shared declaration extraction for symbol lookup and outlines | `share-symbol-declaration-extraction` · [#542](https://github.com/mortenbroesby/astrograph/pull/542) | [Refactor tasks](../openspec/changes/share-symbol-declaration-extraction/tasks.md) |
| P1 | [#458](backlog/458.md) | Preserved Python excerpt candidate and review evidence in [#480](https://github.com/mortenbroesby/astrograph/pull/480) | `select-enclosing-handler-excerpt` | [Excerpt story](../openspec/changes/execute-competitive-code-intelligence/tasks.md#4-read-the-implementation-in-a-bounded-excerpt) |
| P1 | [#458](backlog/458.md) | Delivered Tree-sitter Python excerpts and pinned FastAPI evidence | `parse-python-excerpt-boundaries` · [#482](https://github.com/mortenbroesby/astrograph/pull/482) | [Excerpt story](../openspec/changes/execute-competitive-code-intelligence/tasks.md#4-read-the-implementation-in-a-bounded-excerpt) |
| P1 | [#458](backlog/458.md) | Preserved CLI parser candidate in [#484](https://github.com/mortenbroesby/astrograph/pull/484) | `reuse-clap-for-retrieval-cli` | [Direct CLI retrieval](../openspec/specs/direct-cli-retrieval/spec.md) |
| P1 | [#458](backlog/458.md) | Read exact source from a known path and line range with clap arguments | `read-bounded-source-range` integrated in [#486](https://github.com/mortenbroesby/astrograph/pull/486) | [Range read](../openspec/changes/archive/2026-12-06-read-bounded-source-range/tasks.md) |
| P1 | [#225](backlog/225.md) | Verify the completed historical frontend study on the integrated tree | `historical-frontend-freeze-verification` integrated in [#403](https://github.com/mortenbroesby/astrograph/pull/403) | [Historical verification](backlog/225.md#verified-result-and-remaining-decisions) |
| P2 | [#245](backlog/245.md) | Verify retrieval from a Homebrew source installation | `macos-homebrew-retrieval` integrated in [#251](https://github.com/mortenbroesby/astrograph/pull/251) | [Design](../specs/implementation/native-distribution.md) |
| P2 | [#239](backlog/239.md) | Report grounded study results with separate denominators and safeguards | `offline-grounded-study-report` integrated in [#288](https://github.com/mortenbroesby/astrograph/pull/288) | [Design](../openspec/changes/report-grounded-agent-studies/design.md) |
| P2 | [#238](backlog/238.md) | Measured repeated versus changed query history; broader performance work remains open | `measure-repeated-query-work` · [#309](https://github.com/mortenbroesby/astrograph/pull/309) | [Design](../openspec/changes/measure-repeated-query-work/design.md) |

### Deferred follow-ups from integrated slices

| Priority | Record | Trigger for another contract |
| --- | --- | --- |
| P2 | [#229 · Client and platform coverage](backlog/229.md) | After the Codex adoption baseline, specify the next client/OS pairing and its install, discovery, post-edit citation and shutdown checks. Windows distribution needs a separate release decision. |
| P3 | [#175 · Remaining architecture and API decisions](backlog/175.md) | Revisit unresolved public contracts when the paired client results identify a specific missing or ambiguous operation. The completed projector replay supplies the fixture. |

### Integrated intake records

- [#414 · Developer-agent architecture](backlog/414.md) integrated in [#415](https://github.com/mortenbroesby/astrograph/pull/415). The audit verified one delivery and its recovery controls. Broader autonomy requires repeated evidence.

- [#225 · Matched frontend investigation](backlog/225.md) integrated in [#368](https://github.com/mortenbroesby/astrograph/pull/368). All 36 scheduled trials completed. Available use was 0/9 and every arm had zero grounded answers. Cost per grounded answer is undefined. Retain the native baseline and require comparable grounded passes before drawing a cost conclusion.

- [#299 · Witnessed citation calibration](backlog/299.md) integrated in [#363](https://github.com/mortenbroesby/astrograph/pull/363). The frozen scorer rejected 6 of 9 answers both readers judged grounded. The [#225 matched study](https://github.com/mortenbroesby/astrograph/pull/368) used separate blinded source grading.

- [#224 · Bounded evidence composition](backlog/224.md) integrated in [#360](https://github.com/mortenbroesby/astrograph/pull/360). The prototype delivered more bytes on both projector fixtures with the same two retrieval operations. Defer a client composition trial and public operation pending new evidence.

- [#232 · Typed MCP SDK](backlog/232.md) compared all three tools and both real clients in [#341](https://github.com/mortenbroesby/astrograph/pull/341). [#356](https://github.com/mortenbroesby/astrograph/pull/356) shipped [production adoption](../openspec/changes/archive/2026-11-30-adopt-rmcp/proposal.md) under `production-rmcp`.
- [#229 · Native parity](backlog/229.md) has a verified release matrix in [#322](https://github.com/mortenbroesby/astrograph/pull/322). Additional platforms remain P2.
- [#175 · Scripted projector trace](backlog/175.md) passed on the original and edited trees in [#335](https://github.com/mortenbroesby/astrograph/pull/335). The [#225 client result](https://github.com/mortenbroesby/astrograph/pull/368) retained the retargeted scenario and reported the missing connections.

- [#304 · Native npm distribution](backlog/304.md) shipped as [Astrograph 2.0.0](https://github.com/mortenbroesby/astrograph/releases/tag/v2.0.0).

- [#296 · Aider directed replay](backlog/296.md) completed through [PR #301](https://github.com/mortenbroesby/astrograph/pull/301).

## Delivery and recovery · [#167](https://github.com/mortenbroesby/astrograph/issues/167)

- [x] [Archive historical task contracts](../openspec/changes/archive/2026-12-14-archive-task-contracts/tasks.md) while preserving active work, receipt checks and benchmark replay. [PR #749](https://github.com/mortenbroesby/astrograph/pull/749) verified the split.

- [x] [Deliver the outcome-driven harness epic](../openspec/changes/archive/2026-12-14-deliver-outcome-driven-harness/tasks.md). All 41 checks closed under the [owner-approved exception for 3.3](../openspec/changes/archive/2026-12-14-deliver-outcome-driven-harness/tasks.md#owner-exception-for-33). The original independent review and fresh public replay support the historical stop. [Private replay remains open](#focused-trial-raw-verification).

The [controller workflow archive](../openspec/changes/archive/2026-12-01-improve-controller-workflow/tasks.md) records the findings from the November 28–December 1 session review and the paired delivery fixtures. The qualification replay integrated in [#376](https://github.com/mortenbroesby/astrograph/pull/376) with the stopped result recorded and measurement blocked. Worker preflight integrated in [#378](https://github.com/mortenbroesby/astrograph/pull/378). Exact write scopes and acceptance pins integrated in [#380](https://github.com/mortenbroesby/astrograph/pull/380). Read-only eligibility and resume diagnostics integrated in [#383](https://github.com/mortenbroesby/astrograph/pull/383).

- [x] Establish bounded contracts, isolated execution and verification gates. [Harness foundation](https://github.com/mortenbroesby/astrograph/pull/168)
- [x] Require Rust CI evidence at delivery and document reviewed autonomous merges. [CI gate](https://github.com/mortenbroesby/astrograph/pull/172) · [Merge workflow](https://github.com/mortenbroesby/astrograph/pull/179)
- [x] Rehearse interrupted claim recovery in a disposable checkout. The [rehearsal](SESSION.md#disposable-controller-recovery-rehearsal) rejected a second claim and a second integration.
- [x] Archived the retained citation-replay claim with all four attempts after [owner authorization](https://github.com/mortenbroesby/astrograph/issues/167#issuecomment-7252230436). At archival the ledger recorded zero integrations.
- [x] Ran the [approved Frontend Lab repeat](https://github.com/mortenbroesby/astrograph/pull/219) from base `0e5446f2`. The trusted controller ran `start`, an implementer attempt, `submit`, a read-only verifier attempt, then `ready 220`, `merge 220` and `integrate 220`. The verifier accepted all three criteria for `e41301d5`. [CI](https://github.com/mortenbroesby/astrograph/actions/runs/46237255545) passed and [PR #220](https://github.com/mortenbroesby/astrograph/pull/220) merged as `b9fd511d`. The ledger returned to idle with one integration and the earlier abandoned claim. [Trial commands and results](../benchmarks/frontend-lab/native-repeat.md)
- [x] Compared missing or invalid Rust CI evidence before and after [PR #172](https://github.com/mortenbroesby/astrograph/pull/172). The earlier controller accepted four invalid cases. The updated controller rejected all four. During #220 it also refused readiness while the new CI run was pending. Running the same command after all checks passed succeeded. [Before-and-after evidence](SESSION.md#post-cli-reconciliation-at-144b5f2a)

- [ ] Authenticate a contract-pinned publication on an ordinary offline verifier’s first attempt and reject stale or mismatched receipts before charging the attempt. [Controller evidence](../openspec/changes/verify-publication-receipts/design.md) · [#279](https://github.com/mortenbroesby/astrograph/issues/279)

### Focused trial raw verification

- [ ] The benchmark evidence owner and delivery coordinator still need to reauthenticate the four original [#677](https://github.com/mortenbroesby/astrograph/pull/677) attempts. Resume only if the original private plan, frozen inputs, full traces, terminal and grading records are recovered. Verify the plan against the [published digest](../benchmarks/zustand-heldout/focused-tool-offer/freeze.json), then run the [read-only replay](../benchmarks/zustand-heldout/focused-tool-offer/results.md#read-only-replay) in place. Record the four authenticated slots, the wrapper failure and zero new reservations or launches. A missing or mismatched input keeps this item open.

The [#679 review](https://github.com/mortenbroesby/astrograph/pull/679) and [public audit](../openspec/changes/archive/2026-12-14-deliver-outcome-driven-harness/tasks.md#public-stop-record-replay) preserve the stopped decision. All four slots remain consumed. No replacement trials, qualification, savings or product performance claim follow from archival.

## Product scope · [#173](https://github.com/mortenbroesby/astrograph/issues/173)

- [x] Publish the first developer journey, staged scope and five measurable drivers. [Laptop journey](https://github.com/mortenbroesby/astrograph/pull/177)
- [x] Trace each driver in the [roadmap](../specs/roadmap.md) to a concrete scenario, measurement and milestone. Include negative results and partial coverage. Record owner decisions on scope conflicts and identify thresholds that await baseline evidence. [Reviewed drivers and owner decision](https://github.com/mortenbroesby/astrograph/pull/193)

## Baseline and decision evidence · [#174](https://github.com/mortenbroesby/astrograph/issues/174)

- [x] Replay Aider’s native unranked repository map and bounded, developer-selected source context on the two public comparator questions. [Contract](../openspec/changes/replay-aider-source-context/design.md) · [#296](https://github.com/mortenbroesby/astrograph/issues/296) · [Merged PR #301](https://github.com/mortenbroesby/astrograph/pull/301)

- [ ] Grade the same independently labeled mixed-evidence question on sufficient and restricted Zustand source views, with separate grounded-answer and scoped-abstention denominators. [Frozen contract](../openspec/changes/grade-scoped-abstention/design.md) · [#225](https://github.com/mortenbroesby/astrograph/issues/225)

Completed [discovery diagnosis](../openspec/changes/archive/2026-11-29-diagnose-behavior-discovery/tasks.md) and [scoped follow-up delivery](https://github.com/mortenbroesby/astrograph/pull/235).

- [ ] Complete the [retrieval crate evaluation](../openspec/changes/evaluate-retrieval-crates/tasks.md), from local timing through held-out parser and walker decisions.

- [x] Run the two-task replay pilot and the historical cross-file study. [Pilot](https://github.com/mortenbroesby/astrograph/pull/169) · [Full repository study](https://github.com/mortenbroesby/astrograph/pull/176)
- [x] Pin an unrelated permissively licensed corpus. Independently label a held-out question, acceptable alternatives and abstentions before running retrieval. [Zustand question and evidence](../benchmarks/zustand-heldout/README.md)
- [ ] Run repeated Codex trials and the supported comparators in the [benchmark protocol](../specs/implementation/benchmarks.md). Verify repeatable scoring and inspect one success and one failure against source.
- [ ] Publish paired quality, cost and resource measurements with exact inputs, commands, failures and unknown counters. Use those results to propose Stage 1 thresholds and parser/index experiments for review.

## Stage 1 retrieval contracts · [#175](https://github.com/mortenbroesby/astrograph/issues/175)

Active proposal: [Trace frontend behavior](../openspec/changes/trace-frontend-behavior/proposal.md).

Token-efficiency slice: [compact search results with MUNCH](../openspec/changes/compact-search-results/proposal.md).

Conditional implementation slice: [verify one local import step](../openspec/changes/verify-local-import-step/proposal.md).

- [x] Exercise the local stdio lexical discovery prototype on the refactor journey. [Prototype trial](https://github.com/mortenbroesby/astrograph/pull/178)
- [ ] Use the agreed drivers from #173 and reviewed evidence from #174 to settle the [API](../specs/api-design/README.md) and [architecture](../specs/architecture/README.md). Specify versioning, byte and line coordinates, duplicate selection, refresh, stale handles, partial coverage, invalid roots and serialized budgets.
- [ ] Record alternatives, costs and reversal criteria for parser/index decisions in the [ADR log](../specs/architecture/adrs.md). Obtain owner review for consequential choices.
- [ ] Derive dependency-ordered execution contracts with fixtures and fresh Codex acceptance. Link each slice to its driver and benchmark evidence. Revisit Copilot after the post-edit navigation milestone.

The [selected-source capability](../openspec/specs/selected-source/spec.md) verifies a declaration across edits. [Delivery and acceptance evidence](https://github.com/mortenbroesby/astrograph/pull/198).

## Rust verification · [#180](https://github.com/mortenbroesby/astrograph/issues/180)

- [x] Publish implementation and independent review guidance with source provenance. [Exact source](https://github.com/mortenbroesby/astrograph/pull/181) · [Rust review](https://github.com/mortenbroesby/astrograph/pull/182)
- [x] Exercise generated Unicode line ranges, checkout isolation, deterministic ordering and excerpt limits at the public adapter. [Generated cases](https://github.com/mortenbroesby/astrograph/pull/183) · [Isolation and limits](https://github.com/mortenbroesby/astrograph/pull/184)
- [x] Record when property tests, fuzzing, dependency checks and performance tools justify their costs in the issue’s tool evaluation.
- [x] Reject shifted offsets, falsely complete lexical coverage and serialized budget overruns. [Byte ranges](https://github.com/mortenbroesby/astrograph/pull/187) · [Coverage](https://github.com/mortenbroesby/astrograph/pull/188) · [Serialized budgets](https://github.com/mortenbroesby/astrograph/pull/189)
- [x] Run the [selected-source stale-read and fresh-discovery cases](../benchmarks/selected_stdio.py) against the public stdio adapter in CI.
- [x] Record independent verifier outcomes for deliberate failures and compare representative agent friction before and after the guidance change. [Paired implementation and review evidence](https://github.com/mortenbroesby/astrograph/issues/180)

The [source coverage change](../openspec/specs/search-source-coverage/spec.md) defines when the lexical pilot reports a gap. The [serialized budget change](../openspec/specs/search-result-budget/spec.md) defines the wire measurement and boundary checks.

## Closed issue dispositions

| Issue | Recorded outcome |
| --- | --- |
| [#891](backlog/891.md) | [TypeScript caller coverage](../openspec/changes/archive/2026-12-19-complete-typescript-caller-coverage/tasks.md) verified on the [merged workspace and pressure replay](https://github.com/mortenbroesby/astrograph/issues/891#issuecomment-7856248013). |
| [#921](backlog/921.md) | [Automatic indexing and bounded search continuations](../openspec/changes/archive/2026-12-18-zero-config-retrieval/tasks.md) merged in [#924](https://github.com/mortenbroesby/astrograph/pull/924). |
| [#167](https://github.com/mortenbroesby/astrograph/issues/167) | Completed the harness bootstrap and recovery rehearsal, archived the historical claim and integrated the independent Frontend Lab contract. Stage 0 benchmark coverage continues under #174. |
| [#53](https://github.com/mortenbroesby/astrograph/issues/53) | Closed as not planned. The proposed default npm release on main with a label opt-out belongs to the earlier package. |
| [#125](https://github.com/mortenbroesby/astrograph/issues/125) | Completed. GitHub records [PR #148](https://github.com/mortenbroesby/astrograph/pull/148) as closing the deprecated transitive prebuild-install dependency issue. |
| [#164](https://github.com/mortenbroesby/astrograph/issues/164) | Closed as not planned. The issue records no further requirement. |

## Session handoff

For a new session read the latest run handoff, open draft PR heads, and the runner status in the owning checkout. Local claims survive restarting the agent and terminal. On laptop loss, recover the PR commit and its published evidence. Treat an unreconciled native side effect as unknown before taking another claim. Cross-machine coordination remains a future decision.

The [full-corpus integrity baseline](../benchmarks/README.md#full-repository-cross-file-baseline)
adds a frozen two-hop development question and six native trials to the Stage 0
evidence. Next select an independent feature with alternative evidence or
a scoped abstention, freeze its labels, then compare retrieval methods on
the same inputs. The legacy citation-replay claim is tracked under #167.

### Historical eligibility after PR #170

The original citation-replay claim was archived. Its dependent native-baselines contract remains planned. The independent Frontend Lab repeat uses the frozen question, scorer and corpus exporter delivered in [PR #218](https://github.com/mortenbroesby/astrograph/pull/218). The controller integrated the repeat in PR #220.

## Persistent local index · [#203](https://github.com/mortenbroesby/astrograph/issues/203)

Six reviewed stories delivered the opt-in local indexes and their evaluations. [Semantic retrieval decision](../benchmarks/semantic-trial/README.md). [OpenSpec tasks](../openspec/changes/archive/2026-11-29-persistent-local-index/tasks.md) · [Scan baseline and replay](../benchmarks/local-index/README.md)

## Current product contracts

Reconciled on main at `1c26f553` against [#224](https://github.com/mortenbroesby/astrograph/issues/224), [#225](https://github.com/mortenbroesby/astrograph/issues/225) and [#226](https://github.com/mortenbroesby/astrograph/issues/226). The trusted ledger records the Canvas TV repeat and compact-search contract as integrated and citation replay as archived. Historical approved definitions remain reproducible. The controller skips completed and abandoned claims. PR #227 shipped opt-in MUNCH and its fixture and token comparisons. Its eight-hit result saves 121 first-text tokens; default indexing remains the owner's choice. Neither result establishes a lower cost per grounded client answer.

| Order | Developer outcome | Evidence to advance |
| --- | --- | --- |
| 1. Shipped in #235. Inspect later occurrences in a discovered file | Answer the Canvas TV question when the first excerpt shows an import or omits the condition. | Public stdio replay on the pinned full checkout reproduced Canvas TV 2/4 and Orbit 4/4. The adapter at rank 2 returned lines 1–12, missing use at 15. Navigation at rank 9 returned 37–48, missing condition at 36. Exact-file filtering produced the same spans. Exercise one bounded follow-up, verify exact bytes, negative cases, and record cumulative cost. |
| 2. Shipped in [#319](https://github.com/mortenbroesby/astrograph/pull/319). Verify a local binding | Follow the projector UI's distance function into the correct module. | Use the [independently frozen Birthday House rubric](../benchmarks/frontend-lab/birthday-house-oracle.json), including the adjacent wrong function and acceptable test evidence. The public replay confirms both endpoint ranges. Expand to re-exports after a demonstrated gap. |
| 3. Measure the grounded journey | Find out when Codex chooses Astrograph and whether it completes the explanation more cheaply. | Apply the existing benchmark protocol to pre/post-edit tasks, score supported comparator runs and report failures under #225. |

The controller integrated product candidate `2b8b4082` as `0959554b`. Independent review rejected the deliberately shifted byte offset and the same-file wrong citation. All four Canvas TV hops were recovered for 6,248 additional result bytes. Orbit gained no hop for its 813 extra bytes. The ordinary client used zero Astrograph calls; the directed run returned four supported facts using 12 successful calls and three failed calls. Use these findings when judging the value of another lookup or a larger context bundle. [Replay](../benchmarks/frontend-lab/README.md#scoped-occurrence-replay) · [Client observations](../benchmarks/frontend-lab/scoped-client/README.md) · [Exact-head CI](https://github.com/mortenbroesby/astrograph/actions/runs/46244739458)

The controller integrated the named import at `5081385f`. Installed discovery passed in #327 and the scripted trace passed in #335 against the [original and edited labels](../openspec/changes/trace-frontend-behavior/projector-trace-labels.md). #225 retains repeated order-balanced trials and supported comparators. Consult the live ledger before claiming work. [Reconciliation #314](https://github.com/mortenbroesby/astrograph/issues/314)

Scope all three contracts to local frontend source. A verified import relationship, a cited runtime state change and an end-to-end client benefit require different evidence. The first contract can ship independently. Full multi-hop navigation and provider savings remain open.

## Native Rust foundation

The foundation session owns [#229–#234 coordination](https://github.com/mortenbroesby/astrograph/issues/229#issuecomment-7253170926). The product session owns #224–#226, its OpenSpec proposals, the public retrieval contract and the grounded-answer protocol. Both use the shared controller ledger. The foundation queue starts behind the existing scoped-occurrence contract. Promote subsequent items at integration after checking current product needs and file ownership.

| Issue | First deliverable and decision dependency |
| --- | --- |
| #229 | Start the locked release using native pipes from a Unicode checkout. Next run full worktree, cache, build and lint checks on Apple Silicon, Intel macOS and Linux. |
| #230 | Review the source-reader boundary with its owner after native worktree coverage. Establish opened-file identity, private storage and safe fallback under the platform threat model. |
| #233 | Apply the existing Rust skill's crate decision to the locked dependency graph. Trial complementary supply-chain checks and review policy before adoption. |
| #231 | After scoped occurrences, use the existing local-import design and frozen Birthday House labels. The product owner retains the resolver decision. |
| #232 | The [rmcp evaluation](../specs/architecture/rmcp-trial.md) recommends retaining native. The subsequent owner-approved production migration is tracked in the task queue. |
| #234 | After paired grounded-answer evaluation, compare engines under its frozen workload and budget. Benchmark observations and a production replacement are separate decisions. |

Native success means the caller can start the release directly and recover the correct source from the chosen worktree within budget. Each contract carries its own outcome and verification evidence. Native builds alone do not demonstrate faster answers.

### Native launch verified

PR #244 integrated the native release contract at bfa7ba78. The Apple Silicon and x64 MSVC jobs built the locked release and exercised a budgeted search with a Unicode root, multibyte UTF-8 and CRLF. Both negative citation controls were rejected. The Intel macOS development build also passed. The initial read-only review lacked individual native job evidence. Exact candidate receipts and a local executable enabled the independent repeat to verify all criteria. [Native verification](https://github.com/mortenbroesby/astrograph/pull/244)

Current platform work targets macOS and Linux. Windows-specific implementation and CI are deferred. The verified Homebrew source installation and rollback steps are in the [README](../README.md).

## Benchmark measurement

[PR #248](https://github.com/mortenbroesby/astrograph/pull/248) delivered [historical measurement replay](../openspec/specs/benchmark-measurement/spec.md) at `66983bf0`. Offline replay reproduced two deterministic passes and all 12 native verdicts, including both failed citations. Copilot's integrity trials consumed 73.3 seconds for one grounded success. The historical client logs lack portable transcript counts, verified Copilot token-bucket semantics and reliable pricing. The replay covers the frozen workloads. Comparative benefit on fresh clients remains open under [#225](https://github.com/mortenbroesby/astrograph/issues/225). [Archived design and review record](../openspec/changes/archive/2026-11-29-replay-benchmark-measurements/tasks.md)

The [native capture specification](../openspec/specs/native-trial-capture/spec.md) records provider usage across failed attempts ([PR #254](https://github.com/mortenbroesby/astrograph/pull/254)) and measures observed model-visible content through private offline replay ([PR #259](https://github.com/mortenbroesby/astrograph/pull/259)). The [archived design](../openspec/changes/archive/2026-11-29-capture-native-measurements/design.md) documents their measurement boundaries. Comparative agent cost remains open under [#225](https://github.com/mortenbroesby/astrograph/issues/225).

The [paired macOS release study](../benchmarks/local-index/resource-trials/README.md) produced 64 oracle-valid responses on Intel macOS. The same-binary control showed a larger apparent live-query gain than the release comparison, leaving the direction of any speed change unresolved. The harness rejected all four faster stale responses. The next [#238](https://github.com/mortenbroesby/astrograph/issues/238) experiment separates source reads, foreground parsing and index reuse. Synthetic scaling and native Windows resource collection remain open. [Archived design](../openspec/changes/archive/2026-11-29-compare-paired-resource-trials/design.md) · [Verified implementation](https://github.com/mortenbroesby/astrograph/pull/268).

[PR #264](https://github.com/mortenbroesby/astrograph/pull/264) delivered the [grounded comparison gate](../openspec/specs/grounded-journey-comparison/spec.md) under [#239](https://github.com/mortenbroesby/astrograph/issues/239). A synthetic wrong-path candidate reduced apparent seconds per grounded success from 21.20 to 15.90 while losing a pass, and the gate rejected it. The [archived design](../openspec/changes/archive/2026-11-29-compare-grounded-journeys/design.md) specifies the comparison policy. Controlled real-host comparisons and trend reporting require subsequent evidence.

The [directed comparator replay](../openspec/changes/replay-comparator-evidence/design.md) under [#174](https://github.com/mortenbroesby/astrograph/issues/174) and [#237](https://github.com/mortenbroesby/astrograph/issues/237) starts with ripgrep and SigMap on pinned Zustand. It measures discovery and source expansion against independently labeled evidence. Four existing orientation probes supply development evidence. The broader comparator roster and separate agent-cost trials remain open.

The [matched macOS Codex study](../openspec/changes/compare-matched-codex-journeys/design.md) under [#225](https://github.com/mortenbroesby/astrograph/issues/225) schedules four native/directed pairs on the pinned public Zustand hook question. Its result can establish a bounded empirical comparison on that workload. Product retains pre/post-edit behavior tracing and unprompted adoption.

The [limit-description experiment](../openspec/changes/evaluate-limit-description/design.md) tests whether a model-visible range and default can reduce tokens and seconds per grounded success without losing source quality. The grounded run and verified discovery observation are recorded under [#225](https://github.com/mortenbroesby/astrograph/issues/225#issuecomment-7256113050).

The [synthetic scaling study](../openspec/changes/measure-synthetic-retrieval-scaling/design.md) under [#238](https://github.com/mortenbroesby/astrograph/issues/238) varies file count and total source bytes independently. Its pilot observed 8, 32 and 128 foreground parses for the same exact answer at 32,768 source bytes. The registered study measures cold and restarted work with diagnostics-off/on controls.

The [benchmark entrypoint contract](../openspec/changes/archive/2026-11-29-unify-benchmark-entrypoint/design.md) under [#237](https://github.com/mortenbroesby/astrograph/issues/237) consolidates discovery and operation selection for the existing historical, native and paired resource workflows. Their original scorers and record formats continue to own correctness.

The [pinned predecessor comparison](../openspec/changes/archive/2026-11-29-benchmark-typescript-predecessor/design.md) extends #174 on the same Zustand tasks after the ripgrep and SigMap evidence. The first development probe recovered verified declaration source. The frozen two-task result and independent replay are pending.

The [offline grounded study report](../openspec/changes/report-grounded-agent-studies/design.md) under [#239](https://github.com/mortenbroesby/astrograph/issues/239) will present the [matched pilot](../benchmarks/zustand-heldout/matched/README.md) and [controlled description experiment](../benchmarks/zustand-heldout/limit-description/README.md) with separate denominators, quality safeguards, source pins and next steps.

The [per-process counter study](../openspec/changes/archive/2026-11-29-attribute-wait4-resource-counters/design.md) extends #238 with scheduler and page-fault observations from the existing wait4 call. It retains the source-quality gates and historical report compatibility while testing one explanation for same-binary timing variation.

The [portable comparator budget study](../openspec/changes/replay-evidence-budget-curves/design.md) extends the original directed retrieval replay under #225. It measures the cost of reaching independently labelled source facts through complete responses at three fixed budgets.

The [directed limit-description replication](../openspec/changes/replicate-directed-limit-description/design.md) tests #284’s treatment on #292’s independently labelled sufficient-source question with the original proxy, isolated two-file workflows and eight freshly graded real attempts. It depends on both original contracts and retains distinct study denominators.

The [offline catalogue extension](../openspec/changes/extend-offline-benchmark-catalogue/design.md) brings the six new source, cost and resource replays under the common command and corrects the paired measurement schema advertised in its help. It follows #237.

- [x] Measure repeated versus changed query history on the same Astrograph release and pinned Zustand source. [Contract](../openspec/changes/measure-repeated-query-work/design.md) · [#238](https://github.com/mortenbroesby/astrograph/issues/238#issuecomment-7258006986) · [Merged PR #309](https://github.com/mortenbroesby/astrograph/pull/309)

[Runtime delivery attribution](../openspec/changes/attribute-runtime-deliveries/design.md) extends #225 using the eight retained Astrograph #284 sessions. It attaches actual search/read and shell invocations to delivered model-visible output while keeping shared and unmatched tokens explicit and preserving the original records.
