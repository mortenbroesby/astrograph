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

### Requirement: Retain selections returned to the caller

Within one MCP session the server MUST retain the last 32 selection handles
included in final search results in returned order. Omitted rows MUST consume
no retention slots. Reads MUST still check current source.

#### Scenario: An empty result under a tight budget

- **GIVEN** a current selection and unchanged eligible source
- **WHEN** 32 later searches each omit all matches under the byte limit
- **THEN** the original handle still returns its exact declaration

#### Scenario: A partial result fills the last slot

- **GIVEN** a current selection followed by 30 other returned handles
- **WHEN** a search returns one handle and omits the remaining matches
- **THEN** the original selection remains readable
- **AND** the next returned handle evicts it and a read reports stale without an excerpt
