## Context

In [the current scan](https://github.com/mortenbroesby/astrograph/blob/96b9855184d9e5b73db9caeb77e7bbfeafb16cc6/src/call_impact.rs#L79-L90), selection loads the target, then every sorted path runs through the analyzer before reverse traversal. The [data-only shortcut](https://github.com/mortenbroesby/astrograph/blob/96b9855184d9e5b73db9caeb77e7bbfeafb16cc6/src/call_hierarchy/analysis.rs#L566-L627) falls back on any unfamiliar node. Reverse lookup checks destination declarations even for calls outside the selected route. Dropping every call-free file would erase legitimate destinations.

### Frozen controls

Use the target and caller bytes from [the #756 replay](https://github.com/mortenbroesby/astrograph/blob/96b9855184d9e5b73db9caeb77e7bbfeafb16cc6/rust/tests/call_impact_pressure.py). All files use UTF-8 and LF. Change only `caller.ts` to `0000-caller.ts` between orders. Each noise file has identical contents within a case. Number filenames from zero with four digits.

| Case | Additional paths | Exact contents per file |
| --- | --- | --- |
| Plain | 650 × `0000-noise-NNNN.ts` | `export {};\n` then `const aI=0;\n` for I from 0 through 419 |
| Typed | Same | Replace only the first declaration with `const a0: number=0;\n` |
| Utilities | 1,100 × `0000-utils-NNNN.ts` | `export function plusI(x: number) { return x + I; }\n` for I from 0 through 69 |

The retained release binary from `96b98551` (SHA-256 `17d740f9fffc96cbb9929d848bb208d31a19ffe196fdf71d3a58d34005c0d3be`) returned complete CLI evidence in both plain orders. Typed and utilities each returned partial coverage with zero unresolved relationships and AST exhaustion. Only the early caller appeared. Unlimited visits recovered the late caller. These are synthetic observations. The 532 unresolved relationships in the field report remain unverified.

## Goals / Non-Goals

Preserve exact current evidence within existing bounds and reduce irrelevant work. A structural candidate is a reason to investigate. Only the binding verifier can establish a relationship. Keep runtime reflection, additional languages and new import semantics outside this initiative.

## Decisions

1. **Structural pass.** Use the existing checked parse and named node traversal. Record the facts needed by the operation, including possible calls, declarations, imports, exports and hazards. Keep byte spans relative to the owning live source. Charge structural work, retain every consulted snapshot and avoid retaining full parse trees across a checkout. Start with the minimum facts to defer call-free providers. Full verification remains available for dynamic scope, malformed or ambiguous inputs.
2. **Target-first traversal.** Build reverse module and symbol candidate lists. Seed with the selected declaration and follow renamed imports, local aliases and supported re-exports. Recompute the frontier for each upstream hop. Deduplicate by checkout, path and span. Preserve shortest paths and existing tie order. Avoid target-text filters because a second hop can lack that spelling.
3. **Demand-driven proof.** Materialize binding facts for a candidate or required destination from the same source. Reuse verified results within the request. Recheck manifests, import context and source before publication. Keep unresolved accounting for disconnected calls. If the analyzer cannot prove complete coverage, retain verified routes and explain the gap. Charge every additional pass and preserve independent budgets. A global increase would only move the failure threshold.
4. **Shared boundaries.** Keep syntax extraction in language-specific code. Reuse snapshot identity, candidate lookup, budgets and proof primitives when a second operation needs them. Direct calls, callback references and upstream routes have distinct semantics. Migrate each with differential fixtures. Avoid speculative cross-language traits and persistent caches until measured reuse justifies them.
5. **Qualification.** Pin versions, corpus revisions, commands, hardware, cache state and limits. Use independent source labels for positive and negative cases. Run external tools separately under the clean-room rules. Report unsupported scenarios separately. Compare time, memory, visits, verified recall, precision and incomplete causes. Never count fewer returned citations as savings.

## Risks / Trade-offs

- A deferred provider can still be imported. Exercise both path orders, a same-name decoy, an unrelated valid edge and a missing provider.
- A missed import can manufacture complete coverage. Preserve unsupported and ambiguous outcomes, invalid syntax, shadowing and dynamic scope.
- Re-parsing selected files can spend visits twice. Measure structural and binding work separately. Include the 1,602-file control, real exhaustion and a tiny output budget.
- Freshness bugs can survive stable filenames. Retarget and edit files in a persistent server and compare with a linked checkout.

## Migration Plan

Deliver the stories in [checklist order](tasks.md). Each slice has a separate reviewed contract. Require a release replay on its merge before advancing. Revert the affected operation if exact evidence or coverage regresses. Keep the existing safety limits and avoid a second permanent execution mode.

## Open Questions

Which real checkout and queries can be published with independent labels? What percentage of remaining visits comes from unrelated calls after provider deferral? Measure before choosing a longer-lived index.

## Mixed call control

Story 2 starts with an observed omission on the story 1 squash `fbf921d79694c8d6697075cd926ae0ba60196805`. Use the following four LF-terminated TypeScript modules, with no blank lines inside a file.

| Path | Lines in order |
| --- | --- |
| `target.ts` | `export function target() {}` |
| `barrel.ts` | `export { target as perform } from './target'` |
| `middle.ts` | `import { perform as run } from './barrel'` then `export function middle() { run() }` |
| `entry.ts` | `import { middle } from './middle'` then `export function entry() { middle() }` |

Query `target.ts::target#function` at default depth in CLI and one persistent MCP process. Add 600 files named `0000-noise-NNNN.ts`, numbered 0000 through 0599. Each contains `export {};\n`, then `const aI=0;\n` for I from 0 through 599, then `function local() {}\nfunction uses() { local(); }\n`. Repeat with unlimited visits, then rename just the noise prefix to `zzzz-` and retry at default settings.

| Observation on both surfaces | Coverage | Exact call excerpts in upstream order |
| --- | --- | --- |
| Four files | Complete supported subset | `run()` and `middle() → run()` |
| Noise first | Partial, visits exhausted | No rows |
| Noise first, unlimited | Complete supported subset | Both original routes |
| Noise last | Partial, visits exhausted | Both original routes |

Every observation reported zero unresolved relationships. Require both exact routes regardless of noise order. Verify coverage independently and keep partial status if verification remains incomplete. The 1,602-file exhaustion control must continue to test a real cutoff as traversal evolves.

### Targeted traversal acceptance

Use the four-file control above as the independent source of expected caller identities, import and forwarding sites, declaration spans and call offsets. For both noise prefixes and both creation orders, require the direct route at depth one and both routes at depth two on CLI and persistent MCP. At depth two the caller IDs in order are `middle.ts::middle#function`, then `entry.ts::entry#function`. A supported named forwarding step consumes no additional call depth. Prove a wrong same-name destination cannot satisfy the oracle.

Build a request-local reverse index of potential consumers from checked syntax. At each depth, schedule possible incoming bindings for the selected declaration or its upstream callers before disconnected work. Preserve unresolved accounting and independently verify every route with existing source, configuration, package and binding checks. A candidate is never proof. Charge discovery, expansion and additional syntax passes within the existing limits. Keep memory bounded by the request and do not retain all syntax trees or add a persistent cache. Do not select by filenames, raw target spelling or a global import-first ordering.

The scheduling test must distinguish target-connected candidates from unrelated modules that also import and call functions. Include cycles, same-name decoys, workspace packages and deterministic shortest routes. Keep genuine exhaustion visible when disconnected work is unfinished. The unlimited retry must recover complete coverage for the supported mixed control. Preserve the story 1 cases and the independent file limit. If improved ordering recovers a caller before the old cutoff, check the exact verified rows and partial reason instead of requiring an omitted caller. Keep the 532-relationship field question separate.

## Resolution controls

Measure work per default depth-two `find-call-impact target.ts::target#function` request, without a time threshold. Use fresh CLI processes and compare JSON with persistent MCP. Build release binaries with Rust 1.90.0 on macOS x86_64. Repeat each case twice. Use the four mixed-control modules without noise as the connected case. For the second case add the following disconnected files (UTF-8, LF after each line).

| Path | Lines in order |
| --- | --- |
| `provider.ts` | `export function helper() {}` |
| `calls.ts` | `import { helper } from './provider'` then `export function work() { helper(); helper() }` |
| `missing.ts` | `import { absent } from './missing-provider'` |
| `unusedNN.ts` | `import { helper as valueI } from './provider'` then `export const n = I` for decimal I from 0 to 39, NN padded to two digits |

In disposable source copies, print one stderr marker with the relative path at each call analyzer `BindingIndex::new`, `search::read_source` entry (including publication rechecks), `import_path` entry and actual destination declaration search in the impact reverse index. The last marker uses the caller path and counts a search even if it finds no match. Count neither structural hints nor cache hits as searches. Do not ship probes. Keep all four measurements separate. Module lookups count import resolution attempts, not filesystem operations.

For the third case repeat the second with the exact line in `provider.ts` duplicated. Both calls now have an ambiguous destination. Each must still count as unresolved even if the failed lookup is reused.

| Baseline at `70aaa79b7c3bb281d4ce17a3b12113dfd7cc998d` | Files | Binding passes | Source reads | Module lookups | Destination searches | Unresolved |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Connected | 4 | 4 | 8 | 2 | 3 | 0 |
| With disconnected files | 47 | 47 | 94 | 44 | 5 | 1 |
| With ambiguous provider | 47 | 47 | 94 | 44 | 5 | 3 |

Two runs agreed and matched uninstrumented CLI JSON. Require unchanged results including both exact routes and complete, partial, partial coverage respectively. Require zero binding passes for the 40 unused files and fewer disconnected passes overall. Allow at most one binding pass per path and no additional reads or module lookups. Search once for each destination, including ambiguous results. Expect two searches on the connected case and three on each extended case. Retain the checked source for publication and discard cached proof after each request. These counts describe the fixtures only.

## Relationship controls

Baseline observed on `fe6bb56ef71577e5ba9d6a7f0c51915a5ce44eac` with the unchanged story 3 executable. Use UTF-8 with a final newline, LF except for CRLF in `use.ts`. Create both linked checkouts with identical bytes.

| Path | Lines in order |
| --- | --- |
| `target.ts` | `export function chosen() { return loop() }` then `function loop() { return chosen() }` |
| `decoy1.ts` | `export function chosen() { return 7 }` |
| `other.ts` | `import { chosen as run } from './decoy1'` then `function wrong() { run() }` |
| `use.ts` | `// café 梨`, `import { chosen as run } from './target'`, `export function direct() { run() }`, `export function callback() { schedule(run) }`, `const alias = run`, `export function via() { alias() }`, `export function shadow(run: () => void) { run() }` |

For `target.ts::chosen#function`, check the following half-open byte ranges, paths and source excerpts. Compare direct callees and references on CLI and persistent MCP. Incoming hierarchy is MCP-only.

- Incoming calls in order are `loop` calling `chosen()` in target [68, 76), then `direct` calling `run()` in use [83, 88) and `via` calling `alias()` in use [181, 188).
- References are the local identifier at [68, 74) and imported identifiers in use at [83, 86), [130, 133) and [152, 155). The latter two are a callback argument and alias initializer. The alias invocation is a call through the binding.
- Direct callees of direct and via resolve to target [7, 42). The callback and shadow functions have unresolved call expressions [121, 134) and [234, 239), respectively. The cycle from chosen to loop at [34, 40) reaches [43, 78) and returns to chosen at [68, 76).
- Retarget just the left use import to `./decoy1`. Only the local incoming call and local reference remain for chosen. Both imported calls now resolve to the peer. Keep the right checkout unchanged.

Callers and callees report supported-subset coverage with skipped paths separately and partial coverage for stopped scans. Unresolved callee sites retain their own status. References also mark omissions, skipped files, unrepresentable paths and unresolved imports partial. Impact preserves verified whole routes with explicit gaps. A source change during verification requires a retry.
