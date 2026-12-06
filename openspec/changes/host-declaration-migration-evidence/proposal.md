# Host declaration migration evidence

## Why

The pull-request engineering workflow runs Rust checks on Linux. The declaration migration also needs exact-head macOS build evidence and a hosted replay that starts with data emitted by the pinned Oxc predecessor.

## What changes

- Add two native macOS jobs to engineering verification for declaration-related changes.
- Build and run the exact pull-request source on both hosts. Recreate predecessor cache data in a hosted job and check exact source evidence against a deliberate coordinate error.
- Keep this support work separate from the declaration implementation in #543. The support PR validates the workflow before the migration uses it.

## Capability

- `declaration-migration-verification` defines the hosted checks and the evidence the reviewer can reproduce.

## Impact

The change is limited to engineering CI and focused test helpers. The existing `verify` and `rust` jobs remain the controller's checks. The new jobs use read-only repository access and run without release staging, publishing, or deployment.
