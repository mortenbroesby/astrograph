## ADDED Requirements

### Requirement: Discover explicitly prepared local checkouts

Astrograph SHALL provide a bounded local inventory for explicitly prepared
checkouts in the configured private cache. Its root selection SHALL
distinguish linked worktrees even when names and Git common directories
match. Results SHALL distinguish actionable roots, incomplete preparations,
unavailable storage and omitted records.

#### Scenario: Linked worktrees are prepared and reopened

- **WHEN** a developer prepares two linked worktrees with the same directory name and restarts the client
- **THEN** the inventory lists two distinct roots
- **AND** fresh CLI and MCP processes started with each listed root return only that checkout's current source and coordinates

#### Scenario: A prepared path is unavailable

- **WHEN** a registered root has been removed or replaced
- **THEN** the inventory does not present it as a current selectable checkout
- **AND** it does not substitute another checkout with the same name

#### Scenario: Preparation or inventory cannot be completed

- **WHEN** storage is unavailable or disabled, preparation is partial, or the inventory reaches its bound
- **THEN** the operation reports the limitation without claiming unavailable preparation or silently omitting records
