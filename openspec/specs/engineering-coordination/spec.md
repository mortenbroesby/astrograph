# engineering-coordination Specification

## Purpose

Allow independent engineering contracts to run concurrently in linked worktrees while preserving shared task ownership, dependency receipts and review evidence.

## Requirements

### Requirement: Concurrent local contract ownership

The controller SHALL give each linked worktree at most one active claim and atomically reserve eligible, independent contracts across the local clone. A surviving attempt or an unresolved claim SHALL retain ownership across controller restarts.

#### Scenario: Independent worker makes progress

- **WHEN** one worktree has a running worker and a second worktree requests an approved independent contract with completed dependencies
- **THEN** the second worktree can claim and run that contract while the first worker continues

#### Scenario: Competing claims

- **WHEN** two worktrees race for the same contract or overlapping write scope
- **THEN** at most one conflicting claim is admitted and both owners can inspect the outcome

### Requirement: Durable integration history

The controller SHALL preserve exact-candidate review, dependency and integration evidence across concurrent activity and upgrades.

#### Scenario: Migration during a legacy claim

- **WHEN** a repository still has a live legacy claim
- **THEN** its owner can finish using the installed controller and new claims cannot bypass its ownership

#### Scenario: Completed dependencies

- **WHEN** independent worktrees finish contracts and integrate their reviewed candidates
- **THEN** both receipts survive and dependent contracts become eligible only after all required integrations
