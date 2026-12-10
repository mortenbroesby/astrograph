# declaration-language-support Specification

## Purpose

Make declaration coverage independently verifiable for each language and dialect used by Astrograph's navigation tools.

## Requirements

### Requirement: Register declaration rules by language and dialect

The declaration engine SHALL extract named declarations from registered grammar and rule sets. A registration SHALL be independently verifiable through the shared engine without editing the engine or the public adapters.

#### Scenario: Exercise an additional grammar

- **GIVEN** a test-only registration with its own grammar and declaration rules
- **WHEN** the shared engine processes valid original source for that registration
- **THEN** it returns the independently expected declaration names, kinds, applicable ownership and exact spans
- **AND** production routing exposes the existing supported dialects

#### Scenario: Reject invalid registration during verification

- **GIVEN** test registration with a query that references a nonexistent field or node kind in its pinned grammar
- **WHEN** registration is verified
- **THEN** verification fails and identifies the incompatible grammar or query before publication

### Requirement: Preserve declaration evidence through engine migration

Registered rules SHALL supply the existing declaration evidence for JavaScript, TypeScript and Python in the tools and dialects that already support them.

#### Scenario: Project shared evidence through each navigation tool

- **GIVEN** original source with shared declarations and declarations with tool-specific visibility
- **WHEN** users look up and search exact names or outline the file or directory through CLI and MCP
- **THEN** each supported result preserves the tool's existing scope, ordering, applicable ownership, exact coordinates, budgets and coverage

#### Scenario: Refresh a same-size edit across linked worktrees

- **GIVEN** warm declaration data for two linked worktrees and a same-size edit to one of them
- **WHEN** users repeat declaration navigation after the edit
- **THEN** both adapters use the current source for the requested worktree and agree with a cold run

#### Scenario: Distinguish invalid source from an empty result

- **GIVEN** a supported file with invalid syntax that the parser can recover from and a supported valid file with no matching declarations
- **WHEN** users request declaration evidence
- **THEN** each tool preserves its existing distinction between unresolved or partial coverage and a complete result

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
