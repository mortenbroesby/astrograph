## ADDED Requirements

### Requirement: Select outgoing calls by exact current declaration evidence

The existing MCP outgoing hierarchy SHALL accept exact declaration evidence produced for a verified returned member. The selection SHALL bind the requested checkout-relative function name and declaration span to current source. The hierarchy SHALL withhold outgoing evidence when exact selection is stale, invalid or outside the supported scope. Name-only selections SHALL retain existing behavior.

#### Scenario: Select a function that has a same-name peer

- **GIVEN** a verified returned member identifies one of two same-name functions in the same eligible file
- **WHEN** a caller supplies its exact current declaration evidence to the outgoing hierarchy
- **THEN** the result includes only outgoing calls owned by that selected declaration and reports their usual exact source evidence
- **AND** name-only selection of the ambiguous function still fails

#### Scenario: Reject stale selection after a same-length edit

- **GIVEN** exact declaration evidence for linked checkouts with identical selected source
- **WHEN** one checkout is edited without moving the selected declaration's byte boundaries
- **THEN** its older evidence is rejected, new evidence resolves the current outgoing calls, and selection in the original checkout remains correct
