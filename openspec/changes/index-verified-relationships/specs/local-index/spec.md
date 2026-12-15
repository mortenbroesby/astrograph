## ADDED Requirements

### Requirement: Prepare reusable relationship facts

The existing preparation command SHALL prepare bounded JS/TS relationship facts for the selected checkout, report committed reuse, writes and gaps separately from declaration preparation, and allow fresh CLI and MCP processes to reuse compatible facts without re-extracting unchanged syntax. The local index lifecycle SHALL cover these facts.

#### Scenario: Explicit preparation and restart

- **WHEN** a checkout is prepared twice and queried by a new process
- **THEN** the second run accounts for verified unchanged records as reused and the query avoids repeating their structural extraction
- **AND** preparation coverage is distinct from verified query coverage

#### Scenario: Interrupted or unavailable storage

- **WHEN** preparation is interrupted, disabled, oversized or cannot write
- **THEN** no uncommitted record is counted as prepared and incomplete preparation cannot certify absence
- **AND** live retrieval remains available with its own limits

### Requirement: Revalidate membership and facts

Relationship reuse SHALL validate current membership, contents, dialect, extraction version, root and generation. It SHALL repair or bypass untrusted records and SHALL reject response evidence made stale during a request.

#### Scenario: Edits and changed membership

- **WHEN** a user retargets an import without changing size or timestamp, adds a consumer, or deletes or ignores an earlier consumer
- **THEN** persistent and restarted clients see only current sites and a sibling checkout remains unchanged

#### Scenario: Reset or damaged cache

- **WHEN** reset races a writer or a record loses a candidate, is stale or exceeds decoding limits
- **THEN** the old generation cannot be republished and retrieval recomputes, retries or reports an explicit gap without a false negative presented as complete
