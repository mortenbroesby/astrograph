## Purpose

Let callers choose a smaller search response with the same verifiable source evidence.

## ADDED Requirements

### Requirement: Select a lossless encoding for search hits

The server SHALL accept json, compact and auto on search_code. A compact text item SHALL decode with the pinned MUNCH v1 reference decoder to the original ordered hit records under hits. Every format SHALL satisfy the serialized byte budget and preserve coverage and omission notices.

#### Scenario: Existing caller

- **WHEN** format is absent or json
- **THEN** the first text item contains the existing JSON array

#### Scenario: Repeated hits

- **WHEN** auto can save at least 15 percent of the serialized result for identical hits with lossless MUNCH
- **THEN** the first text item uses MUNCH and decoding preserves source ranges, excerpts and selection handles

#### Scenario: Unfavorable representation

- **WHEN** auto yields smaller savings or a value cannot round-trip through MUNCH
- **THEN** return JSON with the same evidence and enforce the requested budget
