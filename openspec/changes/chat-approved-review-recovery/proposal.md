## Why

Recovering a rejected or exhausted controller review should use the supervising chat's human approval. The repository's existing recovery requires the owner to republish that decision as GitHub comments.

## What Changes

- Allow the supervising chat to record one explicit approval for a specified claim, candidate and evidence digest.
- Archive the original attempts and retain the same owner, scope and workspace reservation for a single fresh verification.

## Capabilities

### New Capabilities

### Modified Capabilities

- `engineering-coordination` uses chat approvals for submitted review recovery.

## Impact

Controller commands and the engineering task guide change. Existing review and integration checks still apply to the exact candidate.
