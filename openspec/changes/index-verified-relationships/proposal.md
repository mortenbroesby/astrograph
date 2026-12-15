## Why

A developer changing a shared Frontend Lab function needs to see every supported use, including invocations inside callbacks, without waiting for another full syntax scan on each follow-up. Preparing 328 declaration records left the same two missing references, the same three reported caller sites out of fourteen invocations and roughly half a second per warm hierarchy request in a [bounded comparison](../../../comparisons/jcodemunch/frontend-lab.md).

## What Changes

- Make upfront preparation useful for JS/TS relationships. Extend `prepare-index` and the existing disposable local store to share versioned per-file syntax facts across CLI, MCP and process restarts.
- Coordinate [concurrent preparations](worktree-reuse.md#three-or-more-agents) while keeping each agent’s worktree, evidence and session handles independent. Trial bounded proactive capture using the existing worker.
- [Reclaim inactive cache data automatically](retention.md) under a bounded disk budget. Keep active worktrees warm and explain deferred cleanup or refill.
- Find potential uses and providers from those facts. Validate only relevant bindings, configurations and destinations before spending query budgets on unrelated files. Keep the same planner for live scans.
- Verify literal TypeScript workspace exports. Distinguish calls inside anonymous callbacks from calls made directly by their enclosing function. Preserve references that never invoke the selected function.
- Gate adoption on exact evidence, measurable work avoided and amortized cost on [Frontend Lab](../../../benchmarks/frontend-lab/README.md). Keep [structural traversal qualification](../build-structural-call-traversal/tasks.md#5-real-checkout-qualification) open until its independent requirements pass.

## Capabilities

### New Capabilities

- `relationship-discovery` — current, bounded discovery and verified call-site attribution across relationship operations.

### Modified Capabilities

- `local-index` — explicit preparation and reuse of relationship facts with independent coverage.
- `semantic-references` — TypeScript workspace export evidence across supported consumer paths.

## Impact

Affects the Rust index, inventory, JS/TS analyzers, workspace resolver, CLI and MCP adapters, output schemas, guidance and benchmark controls. The first delivery is an executable baseline and cost breakdown. No new daemon, external service, competitor dependency, compiler project import, new language or migration of old cache rows. No implementation approval or release is implied by this proposal.
