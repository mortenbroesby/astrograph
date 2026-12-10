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

### Requirement: Resolve symbol references through verified workspace exports

Reference lookup SHALL link supported identifier uses to the selected current declaration through verified literal installed workspace exports. Each reported imported use SHALL include exact use, import and manifest source evidence. A lexical shadow or unused binding SHALL produce no imported use row.

#### Scenario: An installed workspace export retargets

- **WHEN** a supported literal package export moves to another definition in one linked checkout
- **THEN** its current call, callback and value sites identify the new declaration there, exclude the stale target, and leave the untouched checkout correct

#### Scenario: An external or unresolved package relationship is encountered

- **WHEN** the installed link, declaration or manifest cannot be verified or the complete row exceeds the response limit
- **THEN** the lookup withholds the unsupported row and reports applicable partial coverage or omissions
