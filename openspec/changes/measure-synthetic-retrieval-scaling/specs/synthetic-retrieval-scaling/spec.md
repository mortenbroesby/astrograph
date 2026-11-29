## ADDED Requirements

### Requirement: Measure independent corpus dimensions

The harness SHALL measure labelled synthetic retrieval journeys with independently variable file count and eligible source bytes, identified inputs, private cache states and explicit timing and counter boundaries.

#### Scenario: More files at constant total bytes

- **WHEN** multiple generated trees contain the same labelled declaration and total source bytes but different file counts
- **THEN** the report retains their identities, verifies the expected source range and records cold and restarted observations separately

#### Scenario: More bytes at constant file count

- **WHEN** the same number of eligible files contains different amounts of irrelevant source
- **THEN** the report identifies that dimension and compares matched instrumentation conditions with repeated raw observations and host limitations

### Requirement: Replay and reject invalid scale evidence

The harness SHALL reproduce fixture identity, correctness verdicts and summary statistics offline, preserve failures and distinguish missing costs from measured zero.

#### Scenario: Faster wrong answer

- **WHEN** the candidate supplies an adjacent or stale range with a shorter elapsed time
- **THEN** offline grading rejects its source claim, retains the failed observation and excludes the pair from performance conclusions

#### Scenario: Missing data

- **WHEN** a counter is unavailable or an expected sample is missing
- **THEN** the corresponding cost remains unknown and replay flags any incomplete roster
