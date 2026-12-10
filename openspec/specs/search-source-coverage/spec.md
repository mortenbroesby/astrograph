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

### Requirement: Select exact evidence in an already ranked file

When lexical search has ranked an eligible file, Astrograph SHALL preserve that file's rank while selecting a single bounded source excerpt. Selection SHALL use the active checkout and preserve exact paths, lines and half-open byte coordinates. It SHALL retain exact literal evidence and explicitly requested test or example scope.

#### Scenario: Pick the condition that answers a behaviour inquiry

- **GIVEN** a selected source file contains the relevant condition and a different passage that repeats the same option names
- **WHEN** a caller searches for that behavior
- **THEN** the selected excerpt contains the complete labelled condition at the original result and byte limits

#### Scenario: Preserve direct evidence and explicit scope

- **GIVEN** a literal expression request or a request that explicitly seeks a test or example
- **WHEN** a caller searches the active checkout
- **THEN** it retains exact expression evidence and leaves the supporting-file intent intact

#### Scenario: Keep verified coordinates after an edit

- **GIVEN** two linked worktrees with different current source positions in a ranked file
- **WHEN** callers search for the same behavior
- **THEN** each result points to its own exact current bytes and reports any applicable coverage or budget limit

### Requirement: Select assertions from the matched test

For an explicit test query where the ranked passage points to a supported literal test title, search SHALL prefer a bounded exact assertion excerpt from that test when the relevant assertions fit the existing result limits. The selected assertion evidence SHALL stay within the matched callback. File ranking and current source provenance SHALL be preserved. When the test or its assertion span cannot be established within scope, search SHALL return the existing lexical evidence.

#### Scenario: Recover assertions below test setup

- **GIVEN** a ranked TypeScript test file whose matched title precedes a longer setup and a labelled short assertion group
- **WHEN** a caller searches for that test's behavior through CLI or MCP
- **THEN** the selected excerpt contains the complete labelled assertions and retains exact source coordinates and the original response bounds

#### Scenario: Keep neighboring assertions separate

- **GIVEN** a neighboring test has similar words and its own assertions
- **WHEN** the ranked excerpt identifies the first test by its literal title
- **THEN** the selected assertion excerpt belongs to that test and excludes the neighboring test's assertions

#### Scenario: Preserve ownership after an edit

- **GIVEN** moving the relevant assertions changes their line and byte positions in one linked checkout
- **WHEN** both checkouts receive the same test query
- **THEN** each result points to its own current assertion bytes

### Requirement: Complete an overlapping bounded conditional action

For lexical evidence from an existing ranked Python file, Astrograph SHALL prefer a supported overlapping condition and its single direct action when syntax verifies their relationship, the complete exact source fits the earlier excerpt limits and the returned evidence preserves the original matched terms. File ranking and current source provenance SHALL remain consistent.

#### Scenario: An excerpt starts inside a bounded conditional action

- **WHEN** the current lexical excerpt covers part of an exact direct action and its complete conditional fits within the existing excerpt budget
- **THEN** the returned excerpt supplies the condition and the direct action as one exact current source range

#### Scenario: The original excerpt remains the valid evidence

- **WHEN** scope is ambiguous, the complete branch does not fit, or the query explicitly targets an expression
- **THEN** search keeps the applicable existing evidence policy and reports the same source coverage and bounds
