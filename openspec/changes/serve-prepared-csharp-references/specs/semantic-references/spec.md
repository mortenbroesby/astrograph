## ADDED Requirements

### Requirement: Reopen references to a selected C# declaration from prepared compiler evidence

Both public adapters SHALL allow a caller to select one current supported C# declaration and request its references within an explicitly prepared project. The returned source paths, spans and excerpts SHALL come from the verified current files in the active checkout. The result SHALL identify the preparation scope and distinguish an empty observed set from unavailable or incomplete evidence. A complete absence claim SHALL require successful compilation evidence for the same preparation. Reference queries SHALL use bounded, read-only local data access.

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

#### Scenario: Preserve uncertainty with unusable preparation

- **GIVEN** missing, unsupported, malformed, incomplete or over-budget project evidence
- **WHEN** a caller requests references
- **THEN** the result withholds unverified rows and identifies the applicable limitation
- **AND** existing exact source reads remain available
