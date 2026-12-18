# search-result-budget Specification

## Purpose

Keep the compact UTF-8 tool result within a caller-selected byte ceiling while retaining complete hits in rank order.

## Requirements

### Requirement: Bound the serialized search result

For a valid requested budget the adapter MUST return a tool result whose compact UTF-8 JSON encoding fits the requested byte count, including paths, excerpts, escaping, coverage information and notices. The transport envelope and newline are outside the budget.

#### Scenario: One byte below the full result

- **GIVEN** a ranked result with escaped multibyte source text
- **WHEN** the requested budget is one byte short of its full serialized length
- **THEN** the response contains the longest fitting ranked prefix of complete hits with an explicit truncation indication

#### Scenario: Exactly enough room

- **WHEN** the byte ceiling equals or exceeds the encoded size of the full result
- **THEN** the caller receives the same result it would receive without a budget

#### Scenario: No hit fits

- **WHEN** the caller supplies the advertised minimum and even the top hit is too large
- **THEN** the adapter returns an empty hit array, preserves observed source coverage and reports truncation within the ceiling

#### Scenario: Discovery fails

- **WHEN** discovery fails under a valid budget
- **THEN** the adapter returns a bounded tool error

### Requirement: Offer bounded search continuations by default

MCP search SHALL offer applicable source-backed continuations and retry guidance without requiring an environment switch. It SHALL preserve the ranked prefix, current evidence, coverage, public argument validation and serialized response limits.

#### Scenario: A search exposes a verified next step

- **WHEN** a default client finds a supported handler or receives a complete filtered miss
- **THEN** the response can suggest a valid next call without executing it
- **AND** setting the retired experiment variable to zero or one does not change the result

#### Scenario: A suggestion would displace evidence

- **WHEN** a continuation would exceed the search budget
- **THEN** the response omits optional metadata before dropping a fitting hit
- **AND** incomplete coverage never justifies a complete-miss retry
