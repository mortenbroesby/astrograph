# call-chain-changes Specification

## Purpose

Show which verified JavaScript or TypeScript call links changed between pinned local HEAD and current source. The comparison covers supported same-file chains and a direct relative named import from a selected entry. Give exact evidence from each version and disclose where uncertainty or bounds limit the comparison.

## Requirements

### Requirement: Compare an edited call chain with its committed baseline

Astrograph SHALL compare a bounded supported same-file direct call chain from a uniquely selected entry in the active checkout against the same regular source file at the checkout's committed HEAD. Each change SHALL carry exact evidence tied to the source version that supports it.

#### Scenario: An edit adds, removes and redirects reachable calls

- **WHEN** a supported reachable chain changes between committed and live source
- **THEN** the result reports verified additions, removals and any unambiguous redirect with the applicable source excerpts

#### Scenario: Only coordinates move

- **WHEN** a line insertion moves an otherwise unchanged verified chain
- **THEN** the comparison reports no relationship changes

#### Scenario: Evidence, identity or bounds prevent classification

- **WHEN** the baseline or live source cannot be verified or a relevant site cannot be paired confidently
- **THEN** the result identifies incomplete evidence and preserves honest versioned results within the requested bounds

### Requirement: Compare a verified direct imported call before and after a local edit

The existing CLI and MCP call-chain comparison SHALL compare a supported direct call through a relative named import from a uniquely selected JavaScript or TypeScript function. The committed call and destination SHALL use the same pinned revision. The live call and destination SHALL use current source from the active checkout. Any file eligibility and configuration used to resolve each binding SHALL come from that same snapshot.

#### Scenario: An import edit redirects an otherwise identical call

- **WHEN** a single supported direct call redirects from one verified same-name export to another
- **THEN** the comparison reports the redirect with exact versioned source paths, coordinates and excerpts for both call sites and both declarations

#### Scenario: The binding is unchanged after a coordinate shift or in a sibling

- **WHEN** a line insertion leaves the supported relationship unchanged or the same query runs in the untouched linked checkout
- **THEN** the comparison reports no redirect

#### Scenario: Evidence cannot verify a cross-file pair

- **WHEN** either required destination is ambiguous, unsupported, missing or changes during verification
- **THEN** the comparison discloses incomplete coverage and withholds an unverified redirect
- **AND** the existing response budget and verified same-file behavior still apply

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
