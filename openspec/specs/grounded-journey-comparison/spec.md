# grounded-journey-comparison Specification

## Purpose

Compare matched retrieval journeys against pinned evidence and detect a lost grounded answer even when a candidate appears cheaper or its aggregate success count stays the same.

## Requirements

### Requirement: Match and verify all attempts

The comparison SHALL require the frozen workload roster, compatible scoring provenance and independently reproducible per-attempt verdicts before deciding correctness.

#### Scenario: Omitted failure or altered oracle

- **WHEN** a condition omits a scheduled attempt, duplicates a trial or supplies a changed rubric
- **THEN** the command identifies the mismatch and exits 2

#### Scenario: Equal aggregate success hides a loss

- **WHEN** one previously passing attempt fails while another newly passes
- **THEN** the gate identifies the individual regression and exits 1

### Requirement: Reject correctness regressions before interpreting cost

The report SHALL retain failed attempts, show total cost per grounded success and paired deltas at declared boundaries, and expose incomparable or missing evidence.

#### Scenario: Cheaper wrong citation

- **WHEN** a disposable candidate changes a correct source path and halves durations in the frozen three-trial control
- **THEN** both original and synthetic grades are reproducible, the report preserves the candidate failure and diagnostic rates, and the command exits 1

#### Scenario: Missing token observations

- **WHEN** quality can be verified and an optional token numerator is incomplete
- **THEN** the token rate is null with a reason and the report states the quality decision independently

#### Scenario: Identical verified fixture

- **WHEN** both inputs replay the same frozen evidence and all requested quality invariants pass
- **THEN** the command exits 0 and labels the result as a deterministic replay

### Requirement: Check the workspace provider transition before inference

The benchmark SHALL compare all initial request fields under the frozen launch and explicitly validate each permitted transport difference. Unobserved provider fields SHALL remain unknown for that treatment.

#### Scenario: Retained provider request

- **WHEN** the historical shell request has the recorded attribution, matching checkout and valid message annotations
- **THEN** the new diagnostic accounts for every field and the original pilot still reports its stop

#### Scenario: Changed or unverified treatment

- **WHEN** a required value differs, is missing or lacks treatment-specific evidence
- **THEN** the comparison remains blocked before inference and reports the affected boundary without consuming a slot
