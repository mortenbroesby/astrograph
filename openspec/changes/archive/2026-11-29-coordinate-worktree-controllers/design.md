## Context

The v1 controller stores active work, archived claims and integrated dependency receipts under the common Git directory. A single file lock also guards native execution and supervisor recovery. Copying the ledger per worktree would permit duplicate claims and divergent dependency histories.

## Goals

Allow a benchmark worker and a product worker to run concurrently when their approved write scopes are disjoint. Retain local supervision and a repository-wide view of ownership.

## Decisions

Use the existing trusted Python controller and the shared Git directory. Scope a running worker’s lease to its worktree. Serialize competing reservations and integration updates for the clone. Use the contract’s declared write scope to determine conflicts conservatively. Long-lived dependency claims survive process exits.

## Risks and reversal

A controller from an older installation can still access the common Git directory. Quiesce old writers before activation and exercise mixed-version access on a disposable ledger. If the rehearsal loses a receipt or allows competing workers, defer activation. Rollback needs a quiescent repository and reconciliation of every claim created after migration. Shared-host contention remains a benchmark environment variable.
