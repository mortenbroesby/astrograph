## ADDED Requirements

### Requirement: Compare a verified direct call through a local workspace export

The existing CLI and MCP call-chain comparison SHALL compare a supported direct call through a literal named subpath export of one local workspace package. It SHALL use one pinned commit for historical membership, export mapping, source eligibility and declaration evidence, and validate the corresponding live installed workspace binding before publication.

#### Scenario: An export-map edit redirects the same named call

- **WHEN** a supported literal export changes the destination of a call without changing its caller
- **THEN** the comparison reports one redirect with exact versioned call, destination and export-map evidence

#### Scenario: The binding stays on its existing destination

- **WHEN** an unrelated export or the destination body changes without changing the selected binding
- **THEN** the comparison reports no redirect

#### Scenario: The export binding cannot be verified

- **WHEN** package identity, source eligibility, export mapping or installed placement is unsupported, missing, ambiguous or changes during verification
- **THEN** the comparison marks coverage incomplete and withholds an unverified redirect
- **AND** ordinary relative-import and same-file comparison and response bounds remain supported

#### Scenario: TypeScript disables the workspace export map

- **WHEN** the applicable TypeScript configuration disables package export-map resolution in either version
- **THEN** the comparison reports incomplete coverage and withholds a redirect through that export map
