## ADDED Requirements

### Requirement: Select assertions from the matched test

For an explicit test query where the ranked passage points to a supported literal test title, search SHALL prefer a bounded exact assertion excerpt from that test when the relevant assertions fit the existing result limits. The selected assertion evidence SHALL stay within the matched callback. File ranking and current source provenance SHALL be preserved. When the test or its assertion span cannot be established within scope, search SHALL return the existing lexical evidence.

#### Scenario: Recover assertions below test setup

- **GIVEN** a ranked TypeScript test file whose matched title precedes a longer setup and a labelled short assertion group
- **WHEN** a caller searches for that test's behavior through CLI or MCP
- **THEN** the selected excerpt contains the complete labelled assertions and retains exact source coordinates and the original response bounds

#### Scenario: Keep neighboring assertions separate

- **GIVEN** a neighboring test has similar words and its own assertions
- **WHEN** the ranked excerpt identifies the first test by its literal title
- **THEN** the selected assertion excerpt belongs to that test and excludes the neighboring test's assertions

#### Scenario: Preserve ownership after an edit

- **GIVEN** moving the relevant assertions changes their line and byte positions in one linked checkout
- **WHEN** both checkouts receive the same test query
- **THEN** each result points to its own current assertion bytes
