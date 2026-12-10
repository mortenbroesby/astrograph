## ADDED Requirements

### Requirement: Reopen a search result within an explicit text scope

An exact CLI or MCP range request MAY specify an include glob using the checkout-relative semantics of lexical search. The operation SHALL reject a nonmatching path before reading it and SHALL enforce existing source eligibility and response bounds for a matching path. Default eligibility SHALL remain unchanged when no include is supplied.

#### Scenario: Open a scoped text match after an edit

- **GIVEN** lexical search found a readable UTF-8 frontend documentation file under an explicit include
- **WHEN** a caller requests its source range with the same include after an edit
- **THEN** the CLI and MCP return the exact current checkout-relative bytes and coordinates

#### Scenario: Scope and source restrictions still apply

- **WHEN** an include does not match the requested path, or a matching path fails source eligibility checks
- **THEN** the operation returns no source bytes

#### Scenario: Retry a bounded text read

- **WHEN** a scoped text range exceeds an existing response bound and a whole-line prefix fits
- **THEN** a retry with the same include and returned coordinates retrieves the exact current prefix
