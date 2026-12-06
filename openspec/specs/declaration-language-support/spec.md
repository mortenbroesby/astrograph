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
