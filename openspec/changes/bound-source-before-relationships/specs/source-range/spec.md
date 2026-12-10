## ADDED Requirements

### Requirement: Check the exact source budget before optional relationships

When a CLI or MCP source range exceeds the existing serialized response budget without optional relationship evidence, the operation SHALL return its normal budget result and any supported whole-line retry without running relationship syntax analysis. When the source range fits, existing relationship evidence SHALL remain tied to the same current source snapshot and respect the same response bounds.

#### Scenario: An oversized TypeScript JSX range can be retried

- **GIVEN** a current source range includes two verified relationships and its exact source response alone exceeds the adapter's requested budget
- **WHEN** a caller requests that range through CLI or MCP
- **THEN** the adapter returns its existing bounded retry response with the same retry coordinates and performs no caller or destination parsing for optional relationships

#### Scenario: A fitting current source range keeps verified evidence

- **GIVEN** the same source range fits and sufficient budget remains for verified relationships
- **WHEN** a caller requests it through either adapter
- **THEN** the result preserves current source coordinates, verified destinations and existing omission behavior
