## ADDED Requirements

### Requirement: Reproduce distinct source-pinned studies offline

The report SHALL emit deterministic versioned JSON and a readable rendering from original replayed evidence and independently pinned study identities.

#### Scenario: Two accepted studies are available

- **WHEN** a reviewer runs the standalone reporting command on a shallow checkout
- **THEN** it returns the original native/directed and control/candidate arm results, source roots and reproduction commands, with their own questions, measurement boundaries, decisions, limitations and next actions.

### Requirement: Preserve outcome and denominator semantics

The report SHALL retain every scheduled outcome, quality result and failure-inclusive cost denominator, provider subsets and available paired spread.

#### Scenario: A measured numerator is absent or a cohort has no grounded successes

- **WHEN** a study has incomplete usage or zero grounded successes
- **THEN** the affected primary rate is null with a reason and the measured costs and failed attempts remain visible.

#### Scenario: Different workflows share a corpus

- **WHEN** two studies concern the same source but compare different conditions
- **THEN** their independent comparisons remain visible and no cross-study pooled benefit is reported.

### Requirement: Reject unsupported evidence

The report SHALL preserve intact studies while rejecting incompatible, changed or unavailable inputs or an unsupported improvement decision.

#### Scenario: A pinned record is missing or a deliberate negative control is incorrectly accepted

- **WHEN** required evidence or a correctness safeguard fails verification
- **THEN** that study cannot support a benefit claim, retains a fixed failure reason, and the command returns a nonzero status while displaying other intact studies.
