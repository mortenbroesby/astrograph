# discovery-diagnosis Specification

## Purpose

Produce a reproducible benchmark record for each missing step and a reviewed recommendation for the first product change.

## Requirements

### Requirement: Diagnose behavior discovery

Given frozen inputs, the diagnostic replay SHALL account for each labeled hop from candidate discovery through the serialized response.

#### Scenario: A labeled step is absent

- **WHEN** the Canvas TV replay omits a labeled span
- **THEN** the record identifies the first observed stage losing the evidence, or records the missing observation and a probe that would settle it

#### Scenario: A comparison fixture regresses

- **WHEN** a previously recovered Orbit hop disappears
- **THEN** the replay fails and identifies the lost hop
