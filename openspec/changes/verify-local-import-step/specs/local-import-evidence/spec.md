## Purpose

Propose one vertical slice for a relative named TS/TSX import, including a local alias, leading to a directly exported declaration.

## ADDED Requirements

### Requirement: Verify one local import step

For a supported relative named import the retrieval layer SHALL identify the actual import site and its uniquely resolved exported declaration in the active checkout, or indicate why confirmation was unavailable.

#### Scenario: Two sibling exports and an alias

- **WHEN** the caller selects a named import under a local alias and an earlier string repeats its module specifier
- **THEN** the result cites the import syntax and the chosen export with exact ranges and identifies the relationship as an import

#### Scenario: The import is retargeted

- **WHEN** the caller edits the import to another local module and repeats discovery
- **THEN** the result follows the current binding and a divergent sibling worktree retains its own destination
