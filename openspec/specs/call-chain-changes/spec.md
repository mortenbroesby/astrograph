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
