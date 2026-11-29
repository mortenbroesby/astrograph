## Why

A retrieval worker holding a lease for PR #235 prevented a second session from selecting independent benchmark work. Each session already owns a linked Git worktree and an isolated branch.

## What Changes

Permit concurrent execution of independent approved contracts across linked worktrees. Preserve repository-wide claim uniqueness, dependency receipts and merge sequencing during recovery and migration.

## Capabilities

### New Capabilities

- `engineering-coordination` records contract ownership and integration across local worktrees.

## Impact

The trusted Python controller, its ledger and operator instructions change. The existing CI and independent verification receipts remain prerequisites for integration. The scope is one clone on one host.
