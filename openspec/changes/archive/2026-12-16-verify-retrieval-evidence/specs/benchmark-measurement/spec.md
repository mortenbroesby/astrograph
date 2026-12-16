## ADDED Requirements

### Requirement: Grade the evidence needed for a retrieval action

A retrieval regression SHALL check the requested identity or action against
independent current source bytes and distinguish initial from recovered
evidence. Equivalent exact answers SHALL receive credit.

#### Scenario: Another owner has an identical method

- **WHEN** a class swap leaves the same method text at the original location
- **THEN** the check rejects the old owner and accepts the requested class at its new span
- **AND** two qualifying paths remain distinct

#### Scenario: The implementation falls outside the excerpt

- **WHEN** a search returns the relevant path without a required action
- **THEN** the check withholds credit for that excerpt
- **AND** an exact passage containing an accepted action earns credit
