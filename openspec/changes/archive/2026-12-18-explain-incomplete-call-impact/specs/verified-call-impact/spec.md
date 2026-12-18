## ADDED Requirements

### Requirement: Explain an incomplete caller search

CLI and MCP SHALL distinguish a complete search with no supported caller from a search interrupted during syntax analysis. An interrupted query SHALL identify the unfinished phase or scope, preserve current verified routes within response limits and offer a concrete next step that requires no limit adjustment. Each adapter SHALL distinguish this interruption from omitted output even when both occur.

#### Scenario: An uncalled target
- **WHEN** the supported search finishes for an uncalled function
- **THEN** it returns complete status, supported subset coverage and no callers

#### Scenario: Discovery stops before a caller is verified
- **WHEN** syntax analysis stops before verifying a known caller
- **THEN** the empty result reports incomplete status, partial coverage and unfinished analysis with a way to narrow the investigation
- **AND** analysis of the same fixture with sufficient capacity returns that caller

#### Scenario: Discovery stops after a caller is verified
- **WHEN** later syntax analysis stops after a local caller is verified
- **THEN** the result retains the exact current route with partial coverage when it fits
- **AND** a response too small for that route conveys both unfinished analysis and output omission without clipping the route
