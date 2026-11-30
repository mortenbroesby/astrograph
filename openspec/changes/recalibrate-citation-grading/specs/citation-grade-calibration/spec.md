## ADDED Requirements

### Requirement: Independently verifiable prospective freeze

The evaluation SHALL freeze the protocol and held-out packet in separate independently retrievable timestamped receipts, and SHALL seal the exact reader inputs before dispatch and outputs before comparison.

#### Scenario: An independent verifier reconstructs the run

- **WHEN** the verifier replays a completed study using the declared revisions, receipts and retained bytes
- **THEN** it can verify each digest and that the protocol freeze preceded packet generation, the packet freeze preceded dispatch, and the output seals preceded unblinding

#### Scenario: The witness observes a fresh private generation

- **WHEN** a separate witness verifies a clean output location, the pinned command and private input identities, then watches generation after the external start receipt
- **THEN** the packet receipt binds the challenge and inputs to the actual output, transcript and witness record
- **AND** an independent replay rejects a pre-existing packet, reused challenge or evidence outside the interval

#### Scenario: A packet or dispatch cannot be verified

- **WHEN** a receipt is missing, out of order, or doesn't match the retained packet or exact inspected reader inputs
- **THEN** the study fails the acceptance gate rather than certifying the run

### Requirement: Blinded and accountable adjudication

The evaluation SHALL retain two independent reader verdicts and compare agreed judgments with the frozen scorer, preserving disputes and separately reporting abstentions and evidence-control outcomes.

#### Scenario: Two readers disagree about corroboration

- **WHEN** an extra in-view citation outside a historical anchor receives different source judgments
- **THEN** both judgments are retained and the case is counted as disputed outside agreed-case false-accept and false-reject denominators

#### Scenario: A citation has invalid source evidence

- **WHEN** a control gives fabricated coordinates, cites adjacent irrelevant source as support, or points outside the allowed view
- **THEN** the replay identifies the invalid citation and applies the frozen rule without revising historical grades

#### Scenario: Reader context leaks an experimental label

- **WHEN** either actual reader input includes the arm, tool, prior grade, an answer key, or another reader's verdict
- **THEN** the study rejects the run rather than counting its judgments as blind
