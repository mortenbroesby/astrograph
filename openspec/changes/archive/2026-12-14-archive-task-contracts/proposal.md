## Why

By December 14 the queue held 203 contracts. Readers had to reconcile past approvals with a separate delivery ledger to see what remains. PRs #736 and #737 also collided while appending rows.

## What Changes

- Move retired contracts intact to a separate archive. Keep live work and unfinished proof visible.
- Exclude historical records from selection while retaining lookup by ID and receipt-based dependency checks.
- Protect the six Frontend Lab inputs whose readers authenticate their own source.

## Capabilities

### Modified Capabilities

- `engineering-coordination` gains a distinction between selectable work and historical contracts.

## Impact

Affects the installed controller, repository tests and queue maintenance. Product behavior and historical benchmark artifacts stay unchanged.
