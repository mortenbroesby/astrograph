## ADDED Requirements

### Requirement: Same-target follow-up retrieval on pinned Astrograph
The harness SHALL compare repeated and changed prime requests using a fixed target in each matched pair and a source-graded restart and edit.

#### Scenario: Independent warm follow-up
- **WHEN** two fresh-cache journeys run the same target after identical or different primes
- **THEN** the diagnostic records each actual query and boundary, validates source against the unchanged oracle and reports second-response paired differences.

#### Scenario: Edit or failed attempt
- **WHEN** a stage fails or the post-edit response is stale
- **THEN** the full roster and observed prefixes remain inspectable, the affected pair cannot support an improvement and offline validation rejects concealed failures.

#### Scenario: Resource and token attribution
- **WHEN** resource or token counters are reported
- **THEN** the diagnostic identifies the original process or response-text boundary with units and leaves unsupported internal work and agent usage unknown.
