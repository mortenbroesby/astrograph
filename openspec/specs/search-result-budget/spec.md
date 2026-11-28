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
