## ADDED Requirements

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
