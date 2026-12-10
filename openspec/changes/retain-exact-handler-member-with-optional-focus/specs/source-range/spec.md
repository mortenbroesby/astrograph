## ADDED Requirements

### Requirement: Preserve exact handler member evidence through a supported optional nested call

A verified handler with one directly called returned member SHALL retain that member's exact current declaration selection when a following optional static nested member call uses the same verified unwritten receiver. The selection SHALL preserve existing source-coordinate and response limits.

#### Scenario: An optional canvas focus follows a verified direct command

- **GIVEN** the current handler directly invokes one verified returned member and then optionally calls a static nested member through the same receiver
- **WHEN** a caller reads the supported current handler range
- **THEN** the CLI and MCP return the verified direct member's exact selection when it fits
- **AND** the additional optional nested call does not receive unverified destination evidence
