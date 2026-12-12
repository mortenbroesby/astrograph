## ADDED Requirements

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
