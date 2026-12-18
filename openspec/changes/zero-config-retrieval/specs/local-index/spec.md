## ADDED Requirements

### Requirement: Prepare on first source retrieval

Astrograph SHALL start bounded local preparation after delivering a successful source retrieval through either CLI or MCP with default settings. A prepared checkout SHALL be discoverable and resettable whether prepared automatically or explicitly. Later clients SHALL reuse compatible declaration records and supported shared JS/TS reference analysis without setup, subject to existing platform, capacity and source validation rules.

#### Scenario: An agent starts in a fresh checkout

- **WHEN** an agent retrieves source without running setup or setting feature flags
- **THEN** the answer is flushed before automatic preparation starts
- **AND** after normal shutdown a fresh client can reuse the records while verifying current source

#### Scenario: A second agent opens the same checkout

- **WHEN** another process queries the same recently prepared checkout
- **THEN** it avoids a redundant full preparation and follows edits using current contents
- **AND** explicit preparation can still request immediate refresh

#### Scenario: Delivery or storage is unavailable

- **WHEN** a client only connects, lists tools, inspects inventory, resets the cache, fails delivery or opts out of caching
- **THEN** that event starts no automatic preparation
- **WHEN** storage is unsafe, busy or unavailable
- **THEN** retrieval still works and a future eligible client can retry without manual setup

#### Scenario: The checkout changes during preparation

- **WHEN** a checkout is reset or replaced while its work is pending
- **THEN** an old worker cannot register it as the new checkout or publish records in its new generation
- **AND** the next eligible client can rebuild without touching sibling registrations
