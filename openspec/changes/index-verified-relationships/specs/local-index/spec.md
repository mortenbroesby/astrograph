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

#### Scenario: Another agent inspects preparation

- **WHEN** a fresh process lists an explicitly prepared checkout
- **THEN** the inventory reports the last recorded relationship result separately from declaration counts, including deferred work and eviction
- **AND** an absent, interrupted or invalid report is distinguishable from success, and reset or replacement cannot present the previous result as current

#### Scenario: A reader starts before preparation

- **WHEN** a JS/TS reference session misses the shared snapshot and a sibling later publishes compatible records
- **THEN** a subsequent request can reuse them within the existing limits while retaining private work and verifying current source
- **AND** an unavailable snapshot leaves live retrieval available without waiting for a writer

### Requirement: Revalidate membership and facts

Relationship reuse SHALL validate current membership, contents, dialect, extraction version, root and generation. It SHALL repair or bypass untrusted records and SHALL reject response evidence made stale during a request.

#### Scenario: Edits and changed membership

- **WHEN** a user retargets an import without changing size or timestamp, adds a consumer, or deletes or ignores an earlier consumer
- **THEN** persistent and restarted clients see only current sites and a sibling checkout remains unchanged

#### Scenario: Reset or damaged cache

- **WHEN** reset races a writer or a record loses a candidate, is stale or exceeds decoding limits
- **THEN** the old generation cannot be republished and retrieval recomputes, retries or reports an explicit gap without a false negative presented as complete

### Requirement: Coordinate concurrent local clients

Independent clients SHALL reuse compatible immutable facts across worktrees while keeping membership, source verification, resolution, generation and session handles scoped to the requesting checkout or process. Background preparation SHALL coordinate competing publication without requiring foreground queries to wait for a repository build. Each explicit preparation SHALL report its own verified reuse, writes, gaps and inventory status.

#### Scenario: Three agents open related worktrees

- **WHEN** three or more clients prepare related worktrees together and only one checkout has an edited consumer
- **THEN** shared unchanged records are reusable and each client sees only its own current sites and destinations
- **AND** a concurrent writer cannot turn a missed record or an unregistered checkout into a claim of complete preparation

#### Scenario: The publishing client exits or stalls

- **WHEN** the publishing client stops during preparation while others query and prepare
- **THEN** queries retain bounded live fallback and another preparer can resume from committed records without manual cleanup
- **AND** incomplete writes and obsolete generations cannot supply verified evidence

### Requirement: Reclaim disposable index data automatically

The local index SHALL enforce a finite default storage budget through bounded automatic maintenance without requiring a developer cleanup command. It SHALL preserve active reader and writer dependencies across clients, prefer older unused data under pressure, and SHALL NOT discard valid records solely due to elapsed time. It SHALL preserve checkout registrations and reset isolation. Evicted records SHALL be recoverable from current source.

#### Scenario: An old worktree remains active

- **WHEN** a quiet worktree and a newer sibling share objects while other agents create storage pressure
- **THEN** cleanup protects all active dependencies including required ancestors and reclaims eligible inactive data first
- **AND** closing one agent cannot release another agent's protection

#### Scenario: Every candidate is protected

- **WHEN** the target cannot be reached safely
- **THEN** maintenance limits new cache growth, reports deferred work and preserves live queries
- **AND** maintenance resumes automatically when eligible space becomes available

#### Scenario: Reopen after automatic eviction

- **WHEN** a client reopens a registered checkout after its inactive records were reclaimed
- **THEN** the checkout remains identifiable and the client can recover exact current evidence without a manual reset
- **AND** bounded diagnostics distinguish a known cleanup from a reset and separate reusable space from disk space returned

#### Scenario: Interrupted or disabled maintenance

- **WHEN** a cleaner exits during reclamation or caching is disabled
- **THEN** interrupted work cannot invalidate committed live evidence or revive an obsolete generation
- **AND** a disabled client performs no cache maintenance
