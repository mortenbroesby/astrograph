## MODIFIED Requirements

### Requirement: Spend impact visits on relationship analysis

Call impact SHALL use a default of 16 million AST visits per request and skip redundant relationship passes for syntax proven inert while retaining current-source validation and exact supported routes.

#### Scenario: Inert files precede or follow a real caller

- **GIVEN** a target and one direct caller plus 1,600 TypeScript files each containing an empty export and 600 numeric constants
- **WHEN** only the caller filename changes from sorting after the distractions to sorting before them
- **THEN** both default queries finish the supported search with the same exact call and corresponding live caller identity

#### Scenario: A binding uses another spelling

- **WHEN** an alias calls the selected target and another function calls that caller
- **THEN** the supported direct and upstream routes retain their exact evidence even when the target spelling is absent from the upstream file

## ADDED Requirements

### Requirement: Return useful evidence on incomplete discovery

Public JS/TS caller hierarchy, references and impact SHALL spend up to 16 million AST visits by default. When skipped sources, unresolved imports or scope limits prevent a complete answer, the result SHALL mark partial coverage, retain verified findings that fit, identify the gap and provide a next step. Under ordinary response budgets it SHALL identify known skipped and unresolved import files with bounded relative paths. Results SHALL remain within existing safety and response limits.

#### Scenario: An oversized consumer becomes readable

- **GIVEN** a selected TypeScript function, a verified caller and a second caller one byte above the source cap
- **WHEN** an agent requests relationships and removes the extra byte in the same session
- **THEN** the first response reports partial coverage and the skipped file while preserving the verified caller, and the next response includes both live callers

#### Scenario: No supported callers

- **WHEN** a supported target has no callers and all eligible sources were analyzed without unresolved imports
- **THEN** the result distinguishes an empty supported search from an incomplete search

#### Scenario: A valid request reaches the scope limit

- **WHEN** discovery reaches the file or total source bound
- **THEN** the tool returns a machine-readable partial answer with a relevant reason and a next step
