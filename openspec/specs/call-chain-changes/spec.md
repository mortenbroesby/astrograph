# call-chain-changes Specification

## Purpose

Show which verified links in a supported same-file JavaScript or TypeScript call chain changed between local committed HEAD and current source. Give exact evidence from each version and disclose where uncertainty or bounds limit the comparison.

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
