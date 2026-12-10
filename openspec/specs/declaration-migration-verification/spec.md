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

### Requirement: Verify hosted declaration cache against the supported parser baseline

One engineering job SHALL generate the cache with the locked binary built from the pinned, verified Tree-sitter predecessor and verify its original key, payload and checksum. The current candidate and the comparison build SHALL use the supported parser dependencies.

#### Scenario: Exercise reuse and migration

- **GIVEN** independently produced predecessor and candidate cache rows for the same source
- **WHEN** the candidate queries the predecessor cache and then repeats the query in a fresh process
- **THEN** a matching key is reused and a different key is rebuilt once before warm reuse
- **AND** both queries return exact source evidence matching a cache-disabled query
- **AND** the predecessor row remains intact

#### Scenario: Hand off exact-head evidence

- **GIVEN** the engineering run for the candidate has completed
- **WHEN** the supervisor prepares review evidence
- **THEN** the review receives run metadata and byte-identical hosted job logs in the existing controller format
- **AND** the logs identify the tested candidate, predecessor, targets and executable digests
