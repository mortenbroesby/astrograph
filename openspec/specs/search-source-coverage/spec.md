# search-source-coverage Specification

## Purpose

Let callers distinguish a complete lexical search from one with observed gaps while retaining usable hits.

## Requirements

### Requirement: Report observed source coverage

A successful search MUST indicate whether the scan observed any omitted eligible source or unclassifiable path, or any failure to verify an excerpt considered for return. It MUST retain independently verified hits when it reports partial coverage.

#### Scenario: Successfully searched empty scope

- **WHEN** a search enumerates its scope and observes no omissions or matches
- **THEN** it reports complete source coverage and an empty hit array

#### Scenario: An eligible source cannot be decoded

- **GIVEN** an eligible TypeScript file contains invalid UTF-8
- **WHEN** a caller searches the worktree
- **THEN** the result reports partial source coverage even when no hits survive
- **AND** hits from other readable files remain available

#### Scenario: Source repaired

- **WHEN** a new search can read the repaired file and observes no further gaps
- **THEN** it reports complete source coverage
