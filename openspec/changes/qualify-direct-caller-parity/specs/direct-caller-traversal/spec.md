## ADDED Requirements

### Requirement: Compatible direct caller lookup

The server SHALL accept the pinned JSON MCP direct-caller request for a supported declaration and report caller identities and cited call sites from the active checkout, with truthful coverage.

#### Scenario: An existing caller client selects a function

- **WHEN** a client invokes `get_call_hierarchy` with the checkout repository, a supported function symbol ID, direction `callers`, depth one and JSON format
- **THEN** the client can consume the symbol, caller names, relative files, call lines and direct caller count, and verify each reported connection against live source

#### Scenario: A call is aliased or redirected

- **WHEN** a function is called via a supported immutable alias or named import, then a call is edited to use a different binding
- **THEN** the original call resolves to the selected declaration and repeating the request drops the redirected call

#### Scenario: Resolution is uncertain

- **WHEN** a same-name property, shadowing declaration or unsupported dynamic destination is encountered
- **THEN** the server excludes unverified relationships from confirmed callers and discloses applicable limits
