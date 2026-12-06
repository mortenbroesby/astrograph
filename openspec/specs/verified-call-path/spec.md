# verified-call-path Specification

## Purpose

Follow how one selected JavaScript or TypeScript function reaches another and inspect the exact current call and declaration evidence at every hop.

## Requirements

### Requirement: Trace a verified call path between selected functions

The CLI and MCP SHALL resolve two current supported JavaScript or TypeScript function selections in the active checkout and find a shortest verified route within a bounded search of direct calls. A successful path SHALL contain every call edge in order with exact current call-site and declaration coordinates. Equal-length results SHALL be deterministic.

#### Scenario: Verify a multi-file path and its retargeted destination

- **GIVEN** a selected entry and destination linked by two supported calls and a cycle
- **WHEN** a caller requests their path in two linked checkouts with different import targets
- **THEN** each checkout reports the verified route to its own selected destination with exact current evidence
- **AND** the route does not claim an edge to a same-name declaration in the other file
- **AND** revisiting a declaration through the cycle terminates within the query bounds

#### Scenario: Preserve the route across source movement

- **GIVEN** a verified route and an edit that adds only lines above its call sites
- **WHEN** the caller repeats the path query against current source
- **THEN** the same declaration identities are linked with updated exact coordinates

### Requirement: Report the limits of path evidence

Both adapters SHALL enforce supported source, depth, analysis and serialized response bounds. They SHALL distinguish a verified route, an exhausted supported search, and an incomplete search or result. A byte-limited response SHALL indicate incomplete evidence whenever a complete path cannot fit.

#### Scenario: Stop at a hop or byte limit

- **GIVEN** a verified route that exceeds the requested depth or response budget
- **WHEN** a caller requests the route
- **THEN** the result stays within bounds and explains the limit without presenting an incomplete sequence as a verified path
