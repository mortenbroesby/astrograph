# local-index Specification

## Purpose

Allow local coding clients to reuse derived source records across sessions while each worktree supplies its current file membership, contents and citations.

## Requirements

### Requirement: Reuse across clients

The server SHALL automatically reuse compatible derived records in a user-local cache outside the repository when indexing is enabled. Its checkout membership SHALL reflect the selected worktree and current ignore rules. Session handles SHALL remain private to their issuing process.

#### Scenario: Fresh process searches unchanged files

- **WHEN** a second server searches the same unchanged worktree
- **THEN** compatible indexed declarations are reused without reparsing unchanged files and returned evidence matches a live scan

### Requirement: Live source identity

The server SHALL account for current file contents, grammar and index format before reusing records. It SHALL preserve scan ordering, coverage reporting, byte ranges and budgets.

#### Scenario: Same-size edit with restored timestamp

- **WHEN** a declaration changes without a file length or timestamp change
- **THEN** a fresh search returns the updated live evidence and an old handle for the previous contents is stale

#### Scenario: Dirty sibling worktree

- **WHEN** linked worktrees contain different uncommitted contents at the same path
- **THEN** each client receives only evidence matching its selected checkout

### Requirement: Disposable storage

The server SHALL safely recover from missing, unwritable, corrupt or incompatible storage. Concurrent writers and interrupted refreshes SHALL never publish incomplete index state as a complete result.

#### Scenario: Interrupted update

- **WHEN** a process terminates while updating the index
- **THEN** the next search rebuilds or uses a live scan and reports actual source coverage

### Requirement: Automatic local activation

A connected server SHALL use local persistent indexing by default and SHALL create storage only after delivering a response. A private platform cache outside the checkout SHALL be the default. An absolute directory override SHALL be supported. ASTROGRAPH_NO_CACHE=1 SHALL bypass cache reads and writes. Unavailable storage SHALL preserve scan behavior.

#### Scenario: Unconfigured fresh client

- **WHEN** two fresh processes search unchanged files with writable user cache storage and no Astrograph cache settings
- **THEN** the first can populate records after delivery and the second reuses them with live source parity

#### Scenario: Scan-only client

- **WHEN** the server starts with ASTROGRAPH_NO_CACHE=1
- **THEN** the search scans live source without reading or creating cache records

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
