## ADDED Requirements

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
