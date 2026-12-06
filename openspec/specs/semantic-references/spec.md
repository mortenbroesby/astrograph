# semantic-references Specification

## Purpose

Find exact current identifier uses of a selected JS/TS function in its file and through verified relative named imports.

## Requirements

### Requirement: Verify references to a selected function

Both public adapters SHALL identify exact uses of the selected named function binding in supported JavaScript and TypeScript files. The result SHALL distinguish verified same-file and imported uses and identify the current source path and coordinates. A relative named import SHALL be resolved to the selected declaration before its local identifier uses are returned.

#### Scenario: Find a callback use with zero direct callers

- **GIVEN** a selected function that is used as a callback and has zero direct callers
- **WHEN** a caller requests verified references
- **THEN** the exact identifier use appears and its source coordinates open the corresponding current source
- **AND** the existing call hierarchy still reports zero direct callers

#### Scenario: Recheck a relative import after it changes

- **GIVEN** a renamed import of the selected function, a same-name shadowed use and two linked worktrees
- **WHEN** a caller retargets the import in one worktree and repeats the request against both
- **THEN** the edited result reflects the new declaration identity and the unchanged worktree retains its original references
- **AND** the shadowed use is excluded from the selected binding

### Requirement: Report the limits of reference evidence

Both adapters SHALL enforce existing source eligibility and analysis bounds and return a deterministic prefix of complete verified rows when constrained by a response budget. Unsupported input, unresolved targets and limited scope SHALL be visible to the caller.

#### Scenario: Distinguish an empty result from partial coverage

- **GIVEN** a scan or response that reached a configured limit
- **WHEN** the verified references are delivered
- **THEN** the response stays within the configured budget and indicates partial coverage even when zero rows fit
