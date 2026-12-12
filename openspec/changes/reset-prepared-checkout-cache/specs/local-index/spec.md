## ADDED Requirements

### Requirement: Invalidate and refresh one registered checkout

Astrograph SHALL reset derived-cache reuse for a selected, current,
explicitly prepared local checkout. The operation SHALL preserve sibling
inventory and cache reuse and SHALL disclose stale or unavailable
selections. Explicit preparation SHALL rebuild against the selected
checkout's live source.

#### Scenario: Reset one of two warm linked worktrees

- **WHEN** a developer resets a prepared checkout while its linked sibling remains warm
- **THEN** the selected checkout must rebuild its current derived records
- **AND** the sibling retains its registration and continues reusing its own current cache

#### Scenario: Reopen after refreshing an edited checkout

- **WHEN** a developer edits one checkout, resets it and prepares it again
- **THEN** fresh CLI and MCP requests return the exact edited current source from that root and the untouched source from its sibling

#### Scenario: An earlier operation completes after reset

- **WHEN** cache or inventory publication for an earlier operation arrives after a reset
- **THEN** it cannot register or populate the new cache generation

#### Scenario: The selected root cannot be reset

- **WHEN** the selected registration is missing, replaced, unavailable, or caching is disabled
- **THEN** the operation reports that condition and preserves all other checkout registrations and derived records
