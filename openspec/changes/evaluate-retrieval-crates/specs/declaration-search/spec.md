## ADDED Requirements

### Requirement: Look up a named declaration in the selected worktree

The search tool MUST support lexical search by default and an explicit declarations mode for TS, TSX, MTS and CTS. Declarations mode MUST match the exact case-sensitive spelling of supported declaration names, order results by relative path and source position, and preserve distinct definitions up to the requested limit. It MUST return the same verified byte and line coordinates and bounded response format as lexical search.

#### Scenario: Same name in different scopes

- **WHEN** two supported declarations have the requested name
- **THEN** their independently addressable source ranges are eligible for return and an alias or reference alone contributes no definition

#### Scenario: Malformed or edited source

- **WHEN** an eligible file has a syntax error or a selected source changes before verification
- **THEN** its unverified excerpt is omitted and the response indicates partial coverage

#### Scenario: Dependency-free installation in a target repository

- **WHEN** a developer starts the built binary on a linked worktree with no ripgrep executable on PATH
- **THEN** discovery honors its ignore files, omits hidden and symlinked files and searches that worktree
