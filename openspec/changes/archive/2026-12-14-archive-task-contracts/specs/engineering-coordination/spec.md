## ADDED Requirements

### Requirement: Retire historical contracts without granting delivery credit

The controller SHALL consider only active queue entries for new work. Retired IDs SHALL remain discoverable by explicit diagnosis. The repository SHALL reject duplicate IDs within or across the queue and archive. Retirement SHALL preserve original contracts, existing receipts, current ownership, pending replay obligations and the order of retained work.

#### Scenario: An archived approval has no completion receipt

- **GIVEN** a historical approved contract and an active task that depends on it
- **WHEN** a caller requests the historical ID or asks for the next task
- **THEN** the historical task cannot be selected and diagnosis distinguishes it from an unknown ID
- **AND** the dependency stays blocked until a matching integration receipt with any required outcome is present

#### Scenario: A frozen consumer reads a historical input

- **GIVEN** a frozen benchmark that authenticates its own reader and reads a contract from the original path
- **WHEN** a maintainer retires historical work
- **THEN** the benchmark can still read the identical contract and the controller cannot schedule it again
