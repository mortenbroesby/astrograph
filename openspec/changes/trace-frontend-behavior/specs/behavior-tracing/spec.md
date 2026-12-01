## ADDED Requirements

### Requirement: Trace frontend behavior with current source evidence

Astrograph SHALL support discovering and following supported TS/TSX relationships from a behavior description within the requested result budget. Each confirmed step SHALL identify its origin and destination with checkout-relative paths and source-exact ranges. Unresolved or omitted steps SHALL be identifiable.

#### Scenario: Follow a frontend interaction

- **WHEN** a caller starts with a supported behavior description without a filename and follows the relevant results
- **THEN** the caller can recover the handler, adapter and state transition and verify each cited step against the selected checkout

#### Scenario: Ambiguous destination

- **WHEN** multiple same-name declarations exist and source evidence cannot distinguish the target
- **THEN** the result identifies the ambiguity and leaves the relationship unresolved

#### Scenario: Edit or switch worktrees

- **WHEN** an import is retargeted or the destination changes after discovery
- **THEN** fresh traversal cites the current relationship and reading an invalidated selection reports stale
- **AND** another worktree with the same relative paths yields only its own source

#### Scenario: Evidence exceeds the budget

- **WHEN** all evidence cannot fit within the requested serialized result budget
- **THEN** the bounded response identifies omitted evidence and every confirmed relationship returned has verifiable endpoints

#### Scenario: Selective re-export with a distractor

- **WHEN** a module re-exports two declarations and a consumer imports one under a local alias
- **THEN** a confirmed import identifies only the requested binding and cites the actual import syntax even if an earlier string contains the same specifier
- **AND** a caller can distinguish an unresolved re-export from a verified destination

#### Scenario: Computed target

- **WHEN** a followed expression selects a module at runtime and static evidence cannot identify its target
- **THEN** the response identifies the unresolved source site and makes no claim of a confirmed destination or invocation

### Requirement: Inspect matching evidence in a discovered file

A caller SHALL be able to inspect multiple matching sites in an eligible checkout-relative file with enough surrounding lines to read a condition across an ordinary passage boundary. Every returned excerpt SHALL preserve the file's exact source bytes and coordinates under the same coverage, limit and serialized budget rules as search.

#### Scenario: First result shows an import

- **WHEN** discovery identifies an adapter file and its leading passage shows only the import of the requested identifier
- **THEN** a bounded follow-up in that file can recover the later use with source coordinates

#### Scenario: A decision crosses a passage boundary

- **WHEN** a condition and its action lie on opposite sides of a search passage boundary
- **THEN** a follow-up at a matching site can return an excerpt covering both without reading the whole file


### Requirement: Preserve MCP search evidence in structured results

A successful MCP search SHALL provide equivalent matching rows in its
structured and text results. Rows SHALL identify the selected checkout source
with exact paths and ranges, and preserve excerpts or selection handles for
the requested mode. Coverage and truncation metadata SHALL remain available.

#### Scenario: An MCP client consumes only structured JSON

- **WHEN** a caller searches in JSON format and the client renders only the structured result
- **THEN** the caller receives the same ranked hits, source bytes or handles, and source coordinates as a caller reading the existing text hit array

#### Scenario: An MCP client consumes compact search results

- **WHEN** the server selects the compact encoding for compact or automatic format
- **THEN** the reader can decode the same rows from its identified structured payload and from the existing compact text result
- **AND** an encoding fallback preserves the same row and notice semantics

#### Scenario: The two representations exceed the result budget

- **WHEN** the complete serialized MCP result for all hits exceeds the requested byte budget
- **THEN** both representations contain the same bounded ranked prefix and the result identifies truncation
- **AND** metadata and both representations fit the full serialized result budget
