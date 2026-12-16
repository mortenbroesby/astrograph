## ADDED Requirements

### Requirement: Retain selections returned to the caller

Within one MCP session the server MUST retain the last 32 selection handles
included in final search results in returned order. Omitted rows MUST consume
no retention slots. Reads MUST still check current source.

#### Scenario: An empty result under a tight budget

- **GIVEN** a current selection and unchanged eligible source
- **WHEN** 32 later searches each omit all matches under the byte limit
- **THEN** the original handle still returns its exact declaration

#### Scenario: A partial result fills the last slot

- **GIVEN** a current selection followed by 30 other returned handles
- **WHEN** a search returns one handle and omits the remaining matches
- **THEN** the original selection remains readable
- **AND** the next returned handle evicts it and a read reports stale without an excerpt
