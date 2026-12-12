## ADDED Requirements

### Requirement: Verify direct C# interface implementations

Astrograph SHALL resolve direct class implementations for an exact current
C# interface from one explicitly prepared project. It SHALL return
reopenable exact interface, implementation and direct base-list evidence
through CLI and MCP.

#### Scenario: An interface has a verified direct implementation

- **WHEN** a caller selects an unambiguous interface and supplies its current project preparation
- **THEN** the CLI and MCP return the class with a matching compiler implementation relationship and exact current declaration and base-list coordinates

#### Scenario: A same-name or inherited type does not establish a direct relationship

- **WHEN** a candidate has a different compiler identity or lacks a verifiable direct class base occurrence
- **THEN** it cannot be returned as a verified direct implementation

#### Scenario: The prepared snapshot is stale or scoped elsewhere

- **WHEN** the current checkout or an attested source or input no longer matches the preparation
- **THEN** the lookup reports unavailable evidence and ordinary live source retrieval remains usable

#### Scenario: Complete evidence exceeds the caller response budget

- **WHEN** the exact verified rows exceed the requested adapter response budget
- **THEN** the response reports partial coverage and returns only a deterministic prefix of complete evidence rows within the budget
