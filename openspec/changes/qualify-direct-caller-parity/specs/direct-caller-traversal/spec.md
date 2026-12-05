## ADDED Requirements

### Requirement: Direct caller lookup

The server SHALL find direct callers of a supported declaration and report caller identities and cited call sites from the active checkout, with truthful coverage.

#### Scenario: A developer selects a function

- **WHEN** a developer selects a supported function in the active checkout and asks for its direct callers
- **THEN** the result identifies the calling functions and their call sites, and the developer can verify each reported connection against live source

#### Scenario: A call is aliased or redirected

- **WHEN** a function is called via a supported immutable alias or named import, then a call is edited to use a different binding
- **THEN** the original call resolves to the selected declaration and repeating the request drops the redirected call

#### Scenario: Resolution is uncertain

- **WHEN** a same-name property, shadowing declaration or unsupported dynamic destination is encountered
- **THEN** the server excludes unverified relationships from confirmed callers and discloses applicable limits
