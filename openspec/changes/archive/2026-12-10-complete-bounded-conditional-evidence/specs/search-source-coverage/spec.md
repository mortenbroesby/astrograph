## ADDED Requirements

### Requirement: Complete an overlapping bounded conditional action

For lexical evidence from an existing ranked Python file, Astrograph SHALL prefer a supported overlapping condition and its single direct action when syntax verifies their relationship, the complete exact source fits the earlier excerpt limits and the returned evidence preserves the original matched terms. File ranking and current source provenance SHALL remain consistent.

#### Scenario: An excerpt starts inside a bounded conditional action

- **WHEN** the current lexical excerpt covers part of an exact direct action and its complete conditional fits within the existing excerpt budget
- **THEN** the returned excerpt supplies the condition and the direct action as one exact current source range

#### Scenario: The original excerpt remains the valid evidence

- **WHEN** scope is ambiguous, the complete branch does not fit, or the query explicitly targets an expression
- **THEN** search keeps the applicable existing evidence policy and reports the same source coverage and bounds
