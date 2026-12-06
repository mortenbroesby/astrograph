## ADDED Requirements

### Requirement: Suggest an exact retry after a serialized source budget rejection

When an otherwise valid exact range is rejected by the serialized response limit, the adapter SHALL return the longest nonempty whole-line prefix from the requested start that can succeed within the same adapter's budget. The rejection SHALL preserve its reason and withhold source and optional handler evidence.

#### Scenario: Recover from an adapter-specific serialized rejection

- **GIVEN** an eligible source range whose raw bytes fit the source excerpt limit and whose serialized result exceeds the requested budget
- **WHEN** CLI or MCP rejects the request
- **THEN** the returned retry coordinates reflect that adapter's encoded size and the next request returns the exact current prefix under the same limit
- **AND** extending the suggested prefix by one line fails at that limit

#### Scenario: Omit coordinates when the first line cannot fit

- **WHEN** no complete line at the requested start fits the serialized source budget
- **THEN** the rejection exposes no retry range or source

#### Scenario: Preserve successful source and verified relationships

- **WHEN** the original request fits the applicable serialized budget
- **THEN** the response retains its exact range and applicable verified handler evidence
