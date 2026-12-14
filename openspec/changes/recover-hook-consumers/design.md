## Context

The original report used 2.3.0 at application revision `eb70e1912`. Its import syntax, project configuration and 532 unresolved relationships have not been independently recovered. The following original fixture isolates two mechanisms without using application code.

Create a Git root with these files. Each semicolon-separated import and function pair below represents two lines separated by LF, with no semicolon in the source.

| Path | Source |
| --- | --- |
| hook.ts | `export function hook() { return 1 }` |
| direct.ts | `import { hook } from './hook'; export function direct() { return hook() }` |
| index.ts | `export { hook } from './hook'` |
| barrel.ts | `import { hook } from './index'; export function barrel() { return hook() }` |
| other.ts | `export function other() {return 2}` |
| a1/f.ts through aN/f.ts | `import { other } from '../other'; export function f() { return other() }` |

Omit other.ts at N=0. On npm 2.3.0 and main at `edbbe718b521a834882bdfa99670919c608d9258`, `find-references hook.ts hook` and `find-call-impact hook.ts::hook#function` recover only direct.ts at 0 and 15, then neither consumer at 16 and 17. References report the importer configuration limit. Even at zero, `follow-import barrel.ts hook` and `direct-callees barrel.ts::barrel#function` resolve through index.ts.

CLI and MCP agreed on all 16 queries per build in each canonical checkout. For MCP use `find_references`, `find_call_impact`, `follow_import` and `get_call_hierarchy` with direction `callees` and depth 1. Across disposable roots, only the checkout path and checkout-bound selection differed.

## Goals / Non-Goals

Recover source-backed consumers on both adapters. Preserve the difference between an identifier read and execution evidence. Avoid claims about dynamic dispatch, arbitrary barrels, full TypeScript resolution or repository-wide absence.

## Decisions

1. In reference mode, compare decoded imported names before charging importer configuration, as for existing workspace lookups. Keep a mixed import if any source binding can match. A local alias is distinct from the original name. Preserve unsupported syntax handling and actual candidate validation. Raising the directory cap would only move the failure.
2. Keep impact traversal separate. Filtering every call by the initial symbol name loses callers of callers. Evaluate bounded frontier-specific selection with the existing snapshots and shared counters, including when a second hop has a different name.
3. Reuse verified forward evidence for a single explicit named hop. Track exported aliases back to the original binding before pruning by name. Check all three source identities on edits. Keep ambiguous or unsupported edges unresolved. Review the merged relative candidate rules from [#734](https://github.com/mortenbroesby/astrograph/pull/734) before touching resolution.
4. Retain partial status and a concrete reason on exhaustion. Direct the agent to scoped search and source inspection for additional candidates. A text match alone never establishes a caller.

## Risks / Trade-offs

Skipping a plausible import could turn missing evidence into a false absence. Exercise renamed bindings, same-name peers, ignored paths, retargets and genuine exhaustion. Keep global work bounded across hops. If an edge cannot be revalidated, withhold it and report uncertainty.
