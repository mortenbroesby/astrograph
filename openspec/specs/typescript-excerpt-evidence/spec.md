# typescript-excerpt-evidence Specification

## Purpose

Lexical search returns complete evidence for supported TypeScript calls and
overloads within an already ranked file. It preserves current source coordinates,
ranked results, and the caller's response limits.

## Requirements

### Requirement: Complete bounded evidence within the selected file

Lexical search SHALL retain exact current-source coordinates and the existing
ranking and response limits when selecting a supported call or implementation
excerpt within an already ranked file.

#### Scenario: An explicitly queried call crosses the selected passage boundary

- **WHEN** a single supported call overlaps the selected passage and matches
  the explicit expression query
- **THEN** the CLI and MCP return the complete call when the existing passage
  and response limits can hold its exact bytes.

#### Scenario: An overload signature precedes its implementation

- **WHEN** an exact TypeScript function name selects an overload signature
  and the contiguous overload set has one locally valid, same-scope
  implementation
- **THEN** the CLI and MCP prefer the bounded implementation excerpt.

#### Scenario: The candidate relationship is uncertain

- **WHEN** the local syntax, selected scope, query match or response limit
  cannot establish a supported replacement
- **THEN** the CLI and MCP preserve the existing bounded excerpt behavior.

#### Scenario: A linked checkout moves the evidence

- **WHEN** the same source is reopened after a UTF-8 or CRLF edit in one
  linked checkout
- **THEN** every returned replacement carries that checkout's exact bytes
  and coordinates and the sibling remains independently current.
