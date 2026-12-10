# declaration-migration-verification Specification

## Purpose

Record reviewable hosted evidence for declaration changes before integration.

## Requirements

### Requirement: Build and verify declaration changes on native macOS hosts

Engineering pull-request verification SHALL run native Intel and Apple Silicon jobs for relevant declaration, cache, parser dependency and verification changes.

#### Scenario: Exercise the exact pull-request head

- **GIVEN** a pull request changes the declaration migration or its verification
- **WHEN** engineering verification runs
- **THEN** each native macOS job checks out the exact head, builds with the committed lockfile and verifies the compiler host and executable architecture
- **AND** both executables pass the frozen stdio and declaration evidence replay
- **AND** the same source verifier rejects a disposable candidate binary with a deliberately shifted coordinate in a real response

### Requirement: Establish hosted cache provenance

One engineering job SHALL generate the cache with the locked binary built from the pinned Oxc predecessor and verify its original row before checking reuse or migration.

#### Scenario: Verify support with an Oxc head

- **GIVEN** the support pull request still uses the predecessor declaration engine
- **WHEN** it queries the hosted predecessor cache
- **THEN** it reuses the known row and returns exact current source evidence

#### Scenario: Verify migration with a Tree-sitter head

- **GIVEN** a verified predecessor cache and a declaration migration candidate
- **WHEN** the candidate queries the cache in two fresh server processes
- **THEN** the first process rebuilds the declaration data and the second reuses it
- **AND** both return exact source evidence matching a cache-disabled query
- **AND** the predecessor payload and checksum remain intact alongside the new row

#### Scenario: Hand off exact-head evidence

- **GIVEN** the engineering run for the candidate has completed
- **WHEN** the supervisor prepares review evidence
- **THEN** the review receives run metadata and byte-identical hosted job logs in the existing controller format
- **AND** the logs identify the tested candidate, predecessor, targets and executable digests
