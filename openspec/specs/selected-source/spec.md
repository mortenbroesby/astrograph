# selected-source Specification

## Purpose

Let an agent cite the declaration it selected and detect a source edit before reading it.

## Requirements

### Requirement: Read the selected source revision

A selected read MUST return the exact bytes of the selected declaration in its worktree or report that the selection is stale when its file content has changed.

#### Scenario: Duplicate names with current source

- **GIVEN** two files declare a function with the same name
- **WHEN** the caller reads the current handle for the second declaration
- **THEN** the result identifies the second file and contains the exact selected declaration bytes

#### Scenario: Edit between discovery and read

- **GIVEN** a caller selected a declaration and then made a same-length edit to its source
- **WHEN** the caller reads the original handle
- **THEN** the result reports staleness and supplies no excerpt for that handle
- **AND** fresh discovery and selection return the edited bytes
