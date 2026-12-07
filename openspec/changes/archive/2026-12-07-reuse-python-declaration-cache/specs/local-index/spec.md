## ADDED Requirements

### Requirement: Reuse Python declaration search records

Astrograph SHALL reuse compatible derived declarations for supported Python files when exact or ranked symbol search is requested through CLI or MCP and private cache storage is available. The reuse decision SHALL depend on current source bytes and the applicable grammar and extraction identity.

#### Scenario: An unchanged checkout is reopened

- **WHEN** a process completes declaration search and its accepted cache work, and a fresh process searches the same saved Python source
- **THEN** the compatible record is reused and its exact source, coordinates, owner and coverage agree with scan-only search

#### Scenario: An edit preserves file size and timestamp

- **WHEN** a linked checkout modifies Python source without changing its size or timestamp
- **THEN** search uses the new bytes and the unchanged checkout keeps returning the original definition

#### Scenario: Storage or eligible source is unavailable

- **WHEN** the cache cannot be used or an eligible file has incomplete syntax
- **THEN** scan fallback and partial-coverage reporting retain their existing behavior
