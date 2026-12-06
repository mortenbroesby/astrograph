# file-outline Specification

## Purpose

Orient within a known checkout-relative JS/TS or Python file by choosing a supported declaration from a bounded outline and opening current source at its reported coordinates.

## Requirements

### Requirement: Orient within a known source file

The CLI and MCP SHALL accept a literal checkout-relative source path and return a bounded, source-ordered outline of supported top-level functions and classes and direct named class methods. Supported JavaScript, TypeScript and Python rows SHALL identify declaration name, kind, exact coordinates and owning class when applicable.

#### Scenario: Choose a declaration and open its source

- **GIVEN** a supported file with more than one declaration and a known path
- **WHEN** a caller outlines the file through either public adapter and opens a row using the source range reader
- **THEN** the outline identifies the independently labelled declaration and parent and the range returns current source at its reported coordinates

#### Scenario: Distinguish same-name methods after an edit

- **GIVEN** two class methods with the same name in one file and a second linked worktree containing an earlier version of that file
- **WHEN** a caller renames or shifts one method and outlines the path again in both checkouts
- **THEN** the method stays associated with its own class and each result cites the current coordinates of its own checkout

### Requirement: Report file and outline coverage

Both adapters SHALL use existing source eligibility checks, preserve deterministic complete rows within the result and byte bounds, and explicitly report whether the outline is partial. Unavailable, unsupported or unparsable input SHALL be distinguishable from a supported file with zero declarations.

#### Scenario: Bound a long outline

- **GIVEN** an eligible source file with more declarations than the requested budget can serialize
- **WHEN** a caller requests an outline
- **THEN** the result stays within the budget, returns only whole entries in source order and reports the partial coverage

#### Scenario: Reject unavailable and unsupported input

- **GIVEN** a missing, ignored, escaping, ineligible or syntactically invalid source path
- **WHEN** a caller requests an outline
- **THEN** the response reports the relevant unavailable, unsupported or unresolved status without fabricated declarations
