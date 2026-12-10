## ADDED Requirements

### Requirement: Discover syntactic C# classes and class methods

For registered C# source, exact declaration search, named-file lookup and file outline SHALL share class and direct class method extraction through CLI and MCP. Results SHALL preserve source names, owning class where applicable, exact source coordinates and existing response limits. Coverage describes the registered syntactic subset.

#### Scenario: Open a named method in a catalog API class

- **GIVEN** a C# file with a catalog API class and a named handler method
- **WHEN** a caller searches the method, looks it up in the file or outlines the file
- **THEN** the method can be distinguished by its class and current exact source span
- **AND** a bounded source read can reopen the corresponding lines

#### Scenario: Locate a method larger than the excerpt limit

- **GIVEN** a class method that exceeds the existing excerpt limit
- **WHEN** a caller searches or looks up its name and outlines the file
- **THEN** declaration search and lookup preserve their omission and coverage semantics
- **AND** the outline gives the current method coordinates and a bounded read opens the selected lines

#### Scenario: Preserve ambiguity and partial coverage

- **GIVEN** same-name methods and a separate C# file with invalid syntax
- **WHEN** a caller looks for the name and examines coverage
- **THEN** distinct declaration matches remain distinguishable by ownership or coordinates
- **AND** invalid source is reported with incomplete coverage

#### Scenario: Refresh a same-size rename in one linked worktree

- **GIVEN** prepared declaration records for two linked worktrees
- **WHEN** the method name changes to a same-length name in one worktree
- **THEN** the edited worktree matches its cold discovery result
- **AND** the original worktree still returns its own current declaration and source
