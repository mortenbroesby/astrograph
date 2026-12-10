## Decision

Use the existing literal workspace export resolver and its freshness check. Project a module dependency from each supported static named import even if the binding has no references. Preserve the existing relative TypeScript module path behavior. For workspace results, cite the import token and the current manifest slice used to resolve it. Keep each row atomic at the wire limit.

Reuse the existing checkout walk, source and response ceilings. Bound workspace resolution and rechecks during the scan. Verify the importer and export proof before publication. Report recognized but unresolved package relationships within the existing coverage model. Preserve deterministic path and source ordering.

## Verification

Run the pinned workspace fixture and the previous relative TypeScript importer fixture through the installed CLI and MCP. Add one unused named import and verify independently labelled specifier and manifest byte ranges. Retarget the export in a linked checkout and check the stale target, current target and untouched checkout. Verify that a missing installed package link and a tight response budget cannot produce a complete-looking unsupported relationship.
