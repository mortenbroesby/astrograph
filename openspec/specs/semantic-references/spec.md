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

### Requirement: Reopen references to a selected C# declaration from prepared compiler evidence

Both public adapters SHALL allow references to one current C# declaration in an explicitly prepared project. Returned paths, spans and excerpts SHALL come from verified current files in the active checkout. Reference queries SHALL use bounded, read-only local data access.

#### Scenario: Open a project reference from exact source identity

- **GIVEN** trusted compiler evidence for the current project snapshot and one selected C# declaration
- **WHEN** a caller requests references from either adapter
- **THEN** only occurrences bound to that compiler symbol appear
- **AND** each source location opens the corresponding current UTF-8 bytes within the reported response budget

#### Scenario: Invalidate evidence after an edit outside both endpoints

- **GIVEN** a compiler reference in one linked checkout and an independently prepared sibling
- **WHEN** a global import or an input to project evaluation changes, while both endpoints stay byte-for-byte identical
- **THEN** reference lookup withholds the stale row and reports that the preparation is stale
- **AND** a fresh preparation reflects the new project context and the sibling retains its own evidence

### Requirement: Report the scope of prepared C# evidence

The result SHALL identify the preparation scope and distinguish an empty observed set from unavailable or incomplete evidence. A complete absence claim SHALL require successful compilation evidence for the same preparation.

#### Scenario: Preserve uncertainty with unusable preparation

- **GIVEN** missing, unsupported, malformed, incomplete or over-budget project evidence
- **WHEN** a caller requests references
- **THEN** the result withholds unverified rows and identifies the applicable limitation
- **AND** existing exact source reads remain available

### Requirement: Preserve relevant reference evidence under import pressure

CLI and MCP SHALL recover verified identifier uses when unrelated relative named imports would otherwise consume the importer configuration budget. Both SHALL retain the existing limits and distinguish partial results from absence.

#### Scenario: Earlier directories import a different binding

- **GIVEN** sixteen earlier directories each import only another named function
- **WHEN** a developer requests references to a directly exported function
- **THEN** the exact later direct use is returned even if locally renamed
- **AND** neither a shadowed name nor an import from a same-name peer is credited

#### Scenario: Relevant directories exceed the limit

- **WHEN** checking possible bindings exhausts the importer configuration budget
- **THEN** the result stays partial with the limiting reason and guidance for scoped source inspection

### Requirement: Verify references through a single named re-export

Both adapters SHALL return current identifier evidence for a use through one verified explicit relative named re-export.

#### Scenario: A barrel forwards a callback

- **GIVEN** a named function forwarded by an index module and passed as a callback
- **WHEN** the developer queries the original binding
- **THEN** the callback use is returned with verifiable import and re-export evidence
- **AND** retargeting the export to another declaration removes that use from the original result

### Requirement: Select an overloaded TypeScript binding

The CLI and MCP SHALL select the implementation as binding owner and exclude declaration tokens from references for contiguous top-level TypeScript overload signatures followed by a single implementation with the same name and matching named-export or local form.

#### Scenario: Local or directly imported call

- **GIVEN** two exported signatures and one matching implementation with a single direct call locally or via a relative named import
- **WHEN** an agent selects the function by file and name
- **THEN** the sole call identifier is returned once with exact current source evidence

#### Scenario: Separate bindings

- **GIVEN** two scopes each containing an independent implementation with the same name
- **WHEN** the agent selects only the file and name
- **THEN** the result does not select a unique implementation or combine evidence across bindings
