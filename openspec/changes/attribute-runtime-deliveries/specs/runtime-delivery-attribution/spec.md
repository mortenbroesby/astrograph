## ADDED Requirements

### Requirement: Attribute observed deliveries without duplicating their portable cost
The private replay SHALL offer optional versioned attribution that joins actual root runtime invocations to model-visible calls across observed event order, while preserving default outputs and previously published evidence.

#### Scenario: Shared visible output
- **WHEN** one delivered parent covers Astrograph and native shell operations
- **THEN** report one shared parent and each delivered token once, with child operation identities limited to allowed public categories

#### Scenario: An operation starts before its model-visible parent is reported
- **WHEN** valid runtime-cell and model-visible identifiers resolve by the end of replay
- **THEN** the result includes the operation and records the out-of-order relationship

#### Scenario: Identity or delivery cannot be established
- **WHEN** a reference, link, operation or delivery is missing, ambiguous, unsupported or incomplete
- **THEN** retain verifiable counts and report unknowns explicitly without implying an Astrograph-only or complete result

#### Scenario: Historical or default replay
- **WHEN** runtime attribution was not requested
- **THEN** the original portable report, evidence digest, call list and public record remain unchanged
