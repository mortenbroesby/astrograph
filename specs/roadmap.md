# From a local checkout to a cited answer

## Product goal

An agent should be able to explain unfamiliar behavior, cite the current source, and use that evidence to make and verify a change. The goal is to make agents more effective than they are with their native tools under equal conditions. Astrograph supplies evidence from one local checkout within the caller’s response budget.

Astrograph serves developers working across languages and mixed-language repositories. Frontend TypeScript and React in Codex CLI were the first release workflow. The verified Python excerpt workflow uses FastAPI through both CLI and MCP.

A daily-use example is “What happens when I press Down on the last row?” Starting with that question alone, the agent should locate the handler, follow the adapter to the state update, and let the developer inspect the source expression behind each step. If a target is selected at runtime, show where the trace stops. After the developer edits the import, repeating the question should follow the active worktree. [Proposed features and scope](../openspec/changes/trace-frontend-behavior/proposal.md)

See the [technical vision](architecture/README.md#technical-vision) for the retrieval operations and ownership behind this journey.

Use observed task failures to select changes. Verify exact source, regressions and negative controls in CI, then repeat the matched task to measure the effect. After consecutive changes miss their intended outcome, seek an independent reassessment before another iteration.

## Priorities for agent effectiveness

1. **Reject invalid experiments before inference.** Check every arm’s [complete initial request](../openspec/changes/archive/2026-12-13-verify-complete-benchmark-request/design.md) and effective runtime against independent expectations. Keep invalid attempts and their costs separate from valid product failures.
2. **Finish a coding task.** Start with the [workspace package export](../engineering/BACKLOG.md#controlled-coding-tasks). Require a working patch on the active target, a failing stale-target control and no sibling regression. Compare shell, MCP, CLI and jCodeMunch at equal quality under the [permanent protocol](implementation/benchmarks.md#permanent-competitive-qualification).
3. **Simplify the next action.** Trace where agents reconstruct arguments, retry, fall back or omit delivered evidence. Test the existing [selection and source paths](api-design/README.md#navigating-from-a-question-to-source) and a smaller ordinary offer with advanced tools still available. Keep defaults until unprompted sessions preserve complete answers and patches at lower effort or improve quality at comparable cost.
4. **Finish consolidation.** Measure cold, warm and edited investigations in the [existing analysis work](../openspec/changes/consolidate-tree-sitter-analysis/tasks.md). Reuse verified snapshots and budgeted excerpts where repeated work is observed. Preserve fresh reads at checkout boundaries, exact coordinates, coverage and abstention.
5. **Test generalisation.** Keep original and edited Restart and original Bass as [regression controls](../openspec/specs/ordinary-restart-acceptance/spec.md). Independently label held-out frontend behaviour, state defects, cross-file refactors, backend API questions and prepared .NET references. Require a second repository before extending a fixture-specific finding.
6. **Document verified scope.** Separate installed replay, ordinary agent outcomes and release availability in public guidance. Keep [unsupported cases](../engineering/backlog/458.md#capability-assessment) visible.
7. **Measure delivery effort.** Extend the [existing evaluation](../docs/agent-workflow.md#set-up-delivery-evaluation) across approved claims, including stopped and open work. Track first-pass acceptance, retries, interventions, elapsed time and known worker costs.

For each trial, identify where required evidence stopped contributing to the outcome. Check retrieval, adapter delivery, agent selection and use, the patch or answer, and the grader separately. Have an independent reviewer reassess the evidence and challenge the grader before using the result to advance a claim or change priorities. [Scoring and negative controls](implementation/benchmarks.md#challenge-the-grader)

## Where we are

[Lexical source search](../src/search.rs) already searches Python, Rust, Go, and other source formats. The current [declaration and selection path](../src/declarations.rs) supports registered JavaScript and TypeScript declarations and the documented Python subset. Verified callers support the JS and TS subset documented in the capability inventory. A [local index](../src/index.rs) reuses work across sessions.

Astrograph can now follow a TypeScript handler from its use site to a directly imported declaration. It checks which binding is active, including when a component parameter shadows the import. The remaining cross-file problem is getting from a developer’s question to a complete, cited answer in ordinary Codex. [Use-site navigation](https://github.com/mortenbroesby/astrograph/pull/425) · [Historical binding results](../benchmarks/declaration-trial/oxc-bindings.md)

The active [Tree-sitter refactor](implementation/tree-sitter-language-expansion.md) starts in the production declaration engine. Deliver Zig first and Rust second. Keep Go parked. Start with a working agent journey and narrow smoke checks, then qualify broader compatibility and cost before promotion. Measure whether an agent can cite the right implementation and verify a change against current checkout bytes.

## Grounded traversal and answers epic

Verified direct JS/TS callers and TSX handler pairing are integrated. [Python handler excerpts](https://github.com/mortenbroesby/astrograph/pull/482) use Tree-sitter and passed the pinned FastAPI and edited worktree checks. [Direct range reads](https://github.com/mortenbroesby/astrograph/pull/486) deliver exact current source by checkout, path and inclusive lines through CLI and MCP, with clap for CLI arguments. Recheck each journey after an edit.

The [epic plan](implementation/grounded-traversal-epic.md) owns milestone order. Its [developer stories and tasks](../openspec/changes/execute-competitive-code-intelligence/tasks.md) link completed work to evidence and name the next acceptance checks. The [capability assessment](../engineering/backlog/458.md) records supported scope, gaps and promotion conditions. Copilot portability follows the ordinary Codex post-edit trace. Qualify each capability by language with independently labelled source and an edit case.

Use the [acceptance scenarios](implementation/acceptance.md) to design a trial and the [benchmark protocol](implementation/benchmarks.md) to score it. The [engineering backlog](../engineering/BACKLOG.md) tracks outstanding decisions and delivery evidence. The [task queue](../engineering/tasks.json) defines individual execution contracts.

The [performance measurement roadmap](../engineering/backlog/238.md#performance-measurement-roadmap) takes repeated use from a current-release baseline to a calibrated PR comparison and a held-out agent study. The [index and cache lifecycle epic](../engineering/backlog/238.md#index-and-cache-lifecycle-epic) tracks warm lookup cost, freshness after edits, and the cache default for each retrieval mode.

## Current delivery priority

All four [focused TypeScript attempts](../benchmarks/zustand-heldout/focused-tool-offer/results.md) received both source facts, but ambient instructions invalidated every first request. The smaller offer remains unqualified.

The [workspace controls](../benchmarks/workspace-repair/README.md) distinguish a correct fix from one that breaks the direct consumer. All four [unscored launches](../benchmarks/workspace-repair/agent-offers/README.md) reached the expected source. The prepared comparator returned stale source at both post-edit checks. The [first ordinary pilot](../benchmarks/workspace-repair/pilot/README.md) stopped before any repair. The [offline check](../openspec/changes/archive/2026-12-13-verify-workspace-provider-envelope/tasks.md) reproduced the stop. Verify live provider attribution separately for each remaining treatment before a new comparison. Verify the patch, direct consumer and exact citations on the edited checkout. Count all attempts and separate invalid launches from product failures.

The installed frontend and prepared C# replays remain useful controls while matched workflow costs are open. [Epic evidence](../openspec/changes/consolidate-tree-sitter-analysis/tasks.md)

Astrograph 2.0.0 shipped through npm and GitHub Releases. Clean public npm installations passed on Apple Silicon and Intel Macs, including stdio source retrieval. [Deployment receipt](../engineering/backlog/304.md#verified-delivery)

Installed tool discovery and directed invocation passed in [#327](https://github.com/mortenbroesby/astrograph/pull/327). The complete scripted projector trace passed on the original and edited worktrees in [#335](https://github.com/mortenbroesby/astrograph/pull/335).

The matched Codex baseline completed 36 trials. None fully grounded the complete
trace, and none of nine unprompted sessions used Astrograph. Cost per grounded
answer is undefined. The next objective is a pass-capable evidence journey with
natural tool selection and lower all-attempt cost. [Matched trial](../benchmarks/frontend-lab/grounded-trace-pairs/results.md).

## Next traversal priority

Use jCodeMunch’s traversal capabilities as a competitive reference. Prioritise a coverage gap when it limits a measured developer journey. Count a feature as delivered when a released or merged Astrograph entry point performs it on a representative checkout and the result passes an independent source check. Compare the same task, target, source revision and budget using each product’s own interface. Record partial language coverage and unsupported cases per feature. [Feature inventory](../engineering/backlog/174.md#feature-set-parity) · [Ranked work](../engineering/BACKLOG.md#priority-index)

### Current traversal work

| Track | Developer question | Current work |
| --- | --- | --- |
| A · Feature-set parity | Which jCodeMunch features can a developer actually use in Astrograph? | Track implemented, partial and unverified capabilities. Verify missing functionality against observed task failures. |
| B · Caller accuracy | Which functions actually call this declaration, including through a simple alias? | Resolve the callee binding, verify each call site against current source and count missed and spurious callers. [Implementation contract](../openspec/changes/qualify-direct-caller-parity/tasks.md) |
| C · Algorithm research | Which algorithms improve code search and traversal on the same developer tasks? | The separate research session compares BM25 variants, excerpt selection and graph-based approaches. Its [first results](../benchmarks/jcodemunch-matched/algorithm-investigation.md) favor testing better excerpt selection. The [edit-chain pilot](https://github.com/mortenbroesby/astrograph/pull/454) supplies a traversal example. |

## Next retrieval decision

The bounded composition diagnostic recovered the same two bindings on both projector fixtures. The composed prototype delivered more bytes with the same number of retrieval operations. Defer a client composition trial and public operation pending new evidence. Improve answer completion and test natural adoption before another client composition comparison. [Diagnostic result](../engineering/backlog/224.md)

The CLI, MCP and shell preflight stopped before the cost comparison. The later held-out control trial narrowed the gap further. All four available Codex sessions searched Astrograph first and then used shell. None cited the complete chain from control to state. [Interface preflight](../benchmarks/native-cli-trial/README.md) · [Held-out controls](../benchmarks/frontend-lab/trace-held-out-controls/results.md)

**Downstream answer-quality check.** After multi-handler links shipped, original and retargeted Restart cited 2/6 and 3/6 facts. Bass passed 5/5. All missed Restart facts reached the agents. The edited agent received the active hook return and left it uncited. Both adapters now suggest exact retry ranges for the observed EOF and excerpt-limit failures. The merged replay verified all seven. Ordinary Restart citation completeness remains open. [Accepted stopped result](https://github.com/mortenbroesby/astrograph/pull/514) · [Range recovery tasks](../openspec/changes/archive/2026-12-06-guide-source-range-retry/tasks.md)

**Serialized range recovery.** CLI and MCP now suggest exact retry ranges for serialized output-budget rejections. Installed Codex restored the requested Restart range from two reads and verified the active hook return. [Serialized range retry tasks](../openspec/changes/archive/2026-12-06-guide-serialized-source-range-retry/tasks.md)

**Returned member navigation.** The merged range reader opens the exact implementation called through the active hook and the existing hierarchy verifies the downstream release edge. The verified member now carries an exact ID for outgoing calls, including when another function shares its name. The merged replay rejected stale evidence after a same-length edit. [Delivered member navigation](../openspec/changes/archive/2026-12-06-resolve-handler-returned-member/tasks.md) · [Exact hierarchy selection proof](../openspec/changes/archive/2026-12-06-select-exact-callee-declaration/tasks.md)

**Exact handler citations.** CLI and MCP now give copyable paths and lines for verified handler connections. The merged original broad replay kept both verified connections and their return citations at 3,955 bytes. The ordinary check verified three of six original Restart facts and four of five Bass facts. The edited answer used a shortened path the exact citation check could not resolve. All required evidence reached the agents, and complete ordinary grounding stays open. [Merged acceptance #533](https://github.com/mortenbroesby/astrograph/pull/533) [Merged citation proof](../openspec/changes/archive/2026-12-06-render-verified-handler-citations/tasks.md) · [Ordinary acceptance](../openspec/specs/ordinary-restart-acceptance/spec.md)

**File outlines.** The merged CLI and MCP can outline a known JS/TS or Python file and open a selected symbol by exact range. [Verified delivery](../openspec/changes/archive/2026-12-06-outline-known-source-file/tasks.md)

**Directory outlines.** CLI and MCP now browse JS/TS and Python declarations by directory or checkout root. Open a row by exact source range. The merged replay checked same-named declarations and edits in linked worktrees. [Directory outline proof](../openspec/changes/archive/2026-12-06-outline-source-directory/tasks.md)

**Symbol search.** CLI and MCP find exact TypeScript and supported Python names and report omitted matches under result limits. Python methods include the owning class. The merged replays checked exact source, linked-checkout renames and installed Codex. [TypeScript proof](../openspec/changes/archive/2026-12-06-checkout-symbol-search/tasks.md) · [Python proof](../openspec/changes/archive/2026-12-06-python-symbol-search/tasks.md)

**Shared declaration extraction.** Exact symbol lookup and outlines share declaration extraction, with each tool keeping its existing scope. The merged replay checked exact source ranges and verified relationships. [Merged refactor](https://github.com/mortenbroesby/astrograph/pull/542)

**Tree-sitter language support.** JS, JSX, TypeScript, TSX, and Python outlines now use registered Tree-sitter rules. TypeScript and Python symbol lookup and search use the same extractor with their existing scopes. The migration replay verified exact UTF-8 and CRLF ranges, linked-checkout edits, cache upgrades, and a test-only Go registration. Registered Tree-sitter also supplies comment-aware excerpts, verified named imports and bounded TSX handler evidence. Verified JS and TS calls and references now share the registered analysis. The release graph uses the registered Tree-sitter engine and Astrograph's own binding analysis. A local install from merged main preserved exact source and current linked-checkout relationships. [Dependency retirement](https://github.com/mortenbroesby/astrograph/pull/571) [Merged implementation](https://github.com/mortenbroesby/astrograph/pull/543) · [Native verification](https://github.com/mortenbroesby/astrograph/actions/runs/47699684208) · [Parser migration evidence](../benchmarks/declaration-trial/oxc-retention.md)

**Ranked symbol search.** CLI and MCP can find TypeScript and Python definitions from partial or split names and return exact current source. [Merged replay](../openspec/changes/archive/2026-12-07-rank-symbol-names/tasks.md)

**Declaration cache reuse.** Fresh CLI and MCP processes reuse TypeScript and Python records and preserve current source after a linked-checkout edit. [Merged proof](../openspec/changes/archive/2026-12-07-reuse-python-declaration-cache/tasks.md)

**Checkout layout.** CLI and MCP show current root files and source directories with exact paths, counts and explicit coverage. [Merged replay](../openspec/changes/archive/2026-12-07-outline-repository-layout/tasks.md)

**Module importers.** CLI and MCP verify direct incoming TS and TSX named import statements, retain exact specifier evidence and recheck edges after a retarget. [Merged replay](../openspec/changes/archive/2026-12-07-find-verified-module-importers/tasks.md)

**Call-chain changes.** CLI and MCP show the added, removed and unambiguously redirected links in a supported same-file JS or TS call chain between committed HEAD and live source. [Merged replay](../openspec/changes/archive/2026-12-07-compare-verified-call-chain/tasks.md)

**Changed symbols.** CLI and MCP identify added, removed and modified named implementations in one tracked Python or TypeScript file, including direct Python methods, with exact before and after source. [Merged replay](../openspec/changes/archive/2026-12-07-compare-changed-symbols/tasks.md)

**Explicit named re-exports.** CLI and MCP can follow one supported relative TypeScript re-export and cite the intermediate export and final function. [Merged replay](../openspec/changes/archive/2026-12-07-follow-explicit-named-reexports/tasks.md)

**Local workspace exports.** CLI call paths and MCP direct callees follow a literal installed workspace export to its exact implementation. An edited manifest retargets the correct linked checkout. [Merged replay](../openspec/changes/archive/2026-12-07-verify-local-workspace-package-export/tasks.md)

**Explicit local declaration preparation.** Prepare one current checkout before the first search. Fresh CLI and MCP reuse committed records and preserve exact source across linked-checkout edits. [Merged replay](../openspec/changes/archive/2026-12-07-prepare-local-declaration-index/tasks.md)

**Static control evidence.** A verified handler can cite its complete static button when the returned source contains the additional label lines. The old response remains exact at tight budgets. [Merged replay](../openspec/changes/archive/2026-12-10-cite-verified-static-controls/tasks.md)

**Conditional evidence.** Search can return an exact short condition and direct action within the original Python excerpt budget. [Merged replay](../openspec/changes/archive/2026-12-10-complete-bounded-conditional-evidence/tasks.md)

**Workspace dependencies.** Find named importers of a verified workspace export, including unused imports, with exact manifest evidence after a retarget. [Merged replay](../openspec/changes/archive/2026-12-10-find-verified-workspace-module-importers/tasks.md)

**Workspace symbol references.** Find actual uses of an exported symbol with exact manifest evidence after a retarget. [Merged replay](../openspec/changes/archive/2026-12-10-find-verified-workspace-symbol-references/tasks.md)

**Workspace reverse call impact.** CLI and MCP now find verified direct and upstream callers of a supported workspace export. [Merged replay](../openspec/changes/archive/2026-12-10-find-verified-workspace-call-impact/tasks.md)

**Direct CLI callees.** Open a handler member in CLI and discover its verified direct callees. [Merged replay](../openspec/changes/archive/2026-12-10-expose-verified-cli-callees/tasks.md)

**Bounded callee continuation.** Follow the exact verified destination and preserve prior evidence when optional selections exceed the response limit. [Merged replay](../openspec/changes/archive/2026-12-10-continue-from-verified-callee-destination/tasks.md)

**Exact Restart command continuation.** The range reader verifies the active command with the optional canvas focus statement present. The installed replay followed held-input release on both source revisions. [Merged replay](../openspec/changes/archive/2026-12-10-retain-exact-handler-member-with-optional-focus/tasks.md)

**Next Restart acceptance.** Reuse the two ordinary Restart questions and the Bass control to measure whether each answer cites every material fact. [Ordinary acceptance](../openspec/specs/ordinary-restart-acceptance/spec.md)

**Within-file search evidence.** The merged selector recovers all seven pinned source labels at unchanged path order and byte limits. The async migration query now returns the matched test’s assertions through CLI and MCP. [Assertion evidence tasks](../openspec/changes/archive/2026-12-07-select-test-assertion-evidence/tasks.md)

**Verified references.** CLI and MCP can open callback and value uses of selected JS/TS functions, including supported direct imports. The Express and retargeted checkout replays passed on merged main. [Verified delivery](../openspec/changes/archive/2026-12-06-find-verified-symbol-references/tasks.md)

**Verified call paths.** Follow two selected functions through exact current call sites. The merged replay covered the edit-chain pilot and a retargeted import with byte-identical peers. [Call-path evidence](../openspec/changes/archive/2026-12-06-trace-verified-call-path/tasks.md)

**Bounded call impact.** From a selected JS/TS function, find direct and second-hop callers and inspect exact current evidence. The merged replay covered a live import retarget and distinct declarations with identical symbol IDs. [Call-impact evidence](../openspec/changes/archive/2026-12-06-find-bounded-call-impact/tasks.md)

The strategic intakes [#314](https://github.com/mortenbroesby/astrograph/issues/314) and [#354](https://github.com/mortenbroesby/astrograph/issues/354) share this outcome. Broader resolution follows a demonstrated gap in the supported syntax. [Binding infrastructure](../engineering/backlog/231.md)
