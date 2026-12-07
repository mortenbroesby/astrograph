## ADDED Requirements

### Requirement: Discover symbols by a partial name

CLI and MCP SHALL offer ranked search over the existing TypeScript and Python declaration scope. Case-sensitive exact names SHALL rank ahead of matches on ordered, case-normalized identifier words and prefixes. Equal scores SHALL be ordered by checkout-relative path and start byte. Existing exact declaration and lexical modes SHALL retain their behavior.

#### Scenario: Find relevant declarations before knowing the full name

- **GIVEN** eligible TypeScript and Python definitions match the `invoice exporter` name words and a file only calls one of those symbols
- **WHEN** a caller uses ranked symbol search in either adapter
- **THEN** the response returns the independently labelled definitions in stable order with exact current source, distinct locations and the Python owner

#### Scenario: Distinguish exact and nearby names

- **GIVEN** matching declarations have different names or equal names in distinct files
- **WHEN** the ranked caller searches by exact name or a distinctive partial name
- **THEN** exact names rank first, only matching declarations are returned and equally ranked definitions retain a stable order

### Requirement: Return bounded current evidence for ranked symbols

Ranked search SHALL return exact current declaration source and coordinates, with the owner when supported. Responses SHALL obey the existing row and byte limits and distinguish omitted results from incomplete coverage.

#### Scenario: Read current evidence after a linked edit

- **GIVEN** a selected definition moves or changes name in one linked checkout
- **WHEN** a caller repeats a ranked query on each checkout
- **THEN** each result reflects its current definition and respects the same row and byte budget
