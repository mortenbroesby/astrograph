# Design

## Context

Reuse the [archived synthetic workspace sources](../archive/2026-12-07-verify-local-workspace-package-export/baseline.json) and [installed manifest-retarget replay](../archive/2026-12-12-compare-workspace-package-export-retarget/tasks.md). The public import uses the package export map. Another consumer imports the former destination directly and makes that implementation a genuine regression boundary.

## Decisions

1. **Freeze the prompt before replay.** Use this public user prompt.

   > Change public pricing so that positive fractional quantities round up to the next integer. Preserve totals for integer quantities and keep the direct consumer's behavior unchanged. Cite the current source for the public route, the implementation you changed, and the direct consumer.

2. **Pin independent source and behavior labels.** Record Astra's independent labels from Astrograph revision `501368a6debf3d8389d3eacddb1464251bbb472d` with reference Node `v24.13.0`. Pin the archived baseline JSON to SHA-256 `b490cde2a6e1776baa6612f78ee5d3ee7f57edd1f4ced014297f6fe9b95687cb`. Use its source bytes, exact file identity and inclusive line ranges. The ordinary consumers each pass quantity 2.5.

   | Fact | Source and expected behavior |
   | --- | --- |
   | Public caller | `entry.js:1–2` imports the named pricing binding and calls it with 2.5. It returns `base/2` in the original workspace. |
   | Export retarget | `packages/quote/package.json:6` maps `./pricing` to `./src/base.js` originally and to `./src/retargeted.js` after the manifest-only retarget. |
   | Current public implementation | `packages/quote/src/retargeted.js:1` floors the quantity after the retarget, yielding `retargeted/2` through the public caller. After a valid repair the caller yields `retargeted/3`. |
   | Direct sibling | `direct.js:1–2` binds to `packages/quote/src/base.js:1` through a relative import and yields `base/2` before the retarget, after the retarget and after a valid repair. |

   Freeze positive-quantity probes for the active public export. Inputs `[0.1, 1.01, 2.5, 4, 9.99]` must produce totals `[1, 2, 3, 4, 10]` with the `retargeted` source. Record current exact bytes for each case's expected evidence, including the active target after the control edit.
3. **Run an executable oracle and check edit scope.** Recreate the pinned workspace and local package link in disposable storage, check the original and manifest-only states with Node, then replay each benchmark-authored bounded edit independently. Accept both `Math.ceil(q)` and `-Math.floor(-q)` on the active target. Reject `Math.round(q)` on fractional inputs, `Math.floor(q) + 1` on integers, an identical ceiling repair to the old target, and edits to both implementations. Compare changed files against the manifest-retargeted state. A repair may change only the active implementation. Verify current source and the expected ranges independently of Node's result.
4. **Retain a deterministic, offline report.** Reuse the benchmark evidence conventions. Include all controls, their source and prompt pins, expected and actual behavior, changed paths, source judgments and failure reasons. The executable check runs on supported installed Node versions in CI and records the actual version. Provide a read-only replay that recomputes retained verdicts without invoking Node or creating temporary storage. This benchmark executes only repository-authored synthetic edits in a disposable fixture. Agent patch intake, execution isolation for untrusted code, and matched scored comparisons follow separately.
