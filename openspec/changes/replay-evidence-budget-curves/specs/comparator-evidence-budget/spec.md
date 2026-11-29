## ADDED Requirements

### Requirement: Replay cumulative evidence at portable content budgets

The harness SHALL preserve complete response delivery order and compare distinct authenticated source facts against the frozen task denominator at fixed portable content-token budgets.

#### Scenario: Follow-up repeats evidence

- **WHEN** successive complete responses contain the same authenticated fact
- **THEN** replay charges both responses and counts the fact once

#### Scenario: A response crosses the budget

- **WHEN** delivery of the next complete response would exceed the budget
- **THEN** the cutoff credits only earlier complete responses and retains all required facts in the denominator

#### Scenario: Invalid or unavailable evidence

- **WHEN** a required attempt is missing or source bytes disagree with the original oracle
- **THEN** replay rejects the invalid record and preserves genuine failed attempts and unknown provider consumption
