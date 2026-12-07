## ADDED Requirements

### Requirement: Prepare current local declaration records explicitly

Astrograph SHALL provide an explicit, bounded command for preparing the declaration cache of a selected local checkout within the existing declaration-search scope. It SHALL distinguish records verified in storage from files left unprepared and report when storage is disabled or unavailable.

#### Scenario: An empty local cache is prepared

- **WHEN** a developer prepares the declaration index of a supported local checkout with private writable storage
- **THEN** a fresh CLI or MCP declaration search can reuse the prepared records while returning the same current source and coordinates as a live scan

#### Scenario: One linked checkout changes before preparation

- **WHEN** the developer prepares one checkout after an edit that preserves file size and timestamp
- **THEN** the prepared record is keyed to the edited contents and fresh searches in the original checkout still return its own current source

#### Scenario: The preparation is incomplete

- **WHEN** caching is disabled, storage is unavailable or the permitted source batch cannot be completed
- **THEN** the operation reports unavailable or partial preparation without claiming storage or coverage it could not verify
