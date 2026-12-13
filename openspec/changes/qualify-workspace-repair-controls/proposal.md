# Proposal

## Why

The [installed workspace replay](../archive/2026-12-12-compare-workspace-package-export-retarget/tasks.md) established that a manifest retarget can leave the same-named former implementation visible. The next step for [#225](../../../engineering/backlog/225.md) and [#458](../../../engineering/backlog/458.md) is to establish that a repair scorer accepts equivalent correct edits and catches a convincing edit to the stale target.

## What Changes

- Freeze one public pricing repair prompt, exact current-source labels and an independently derived Node behavior oracle before scoring.
- Add an offline replay of two trusted repairs and four trusted counterexamples against the archived synthetic workspace fixture.
- Retain executable test, change-scope and exact source-justification results as the benchmark control evidence.

## Capabilities

### New Capabilities

### Modified Capabilities

- **benchmark-measurement** gains a replayable repair-control check for a manifest-retargeted workspace.

## Impact

This adds a bounded Python and Node benchmark and a permanent test. Future agent patch execution and matched arm qualification need their own contracts.
