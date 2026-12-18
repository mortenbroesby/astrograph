## ADDED Requirements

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
