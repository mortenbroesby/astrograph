# source-range Specification

## Purpose

Retrieve exact current source by checkout-relative path and inclusive line range so a developer or agent can verify a citation through either public adapter.

## Requirements

### Requirement: Read exact lines of current source

The CLI and MCP SHALL resolve a checkout-relative file path and one-based inclusive line range against current source in the active checkout. A successful response SHALL report the path, requested line numbers, half-open UTF-8 byte offsets and the exact source slice, including its original line endings.

#### Scenario: Cite specific lines from a known path

- **GIVEN** a UTF-8 file with CRLF line endings and an unterminated final line
- **WHEN** a caller requests a valid line range through either adapter
- **THEN** the response coordinates and excerpt match the byte slice on disk, including the final line when requested

#### Scenario: Read after an edit in one of two worktrees

- **GIVEN** two linked worktrees contain the same relative file path
- **WHEN** the file is edited in one worktree and both receive the same request
- **THEN** each adapter returns the exact current bytes and offsets from its own worktree

### Requirement: Bound file access and responses

The operation SHALL enforce the shared source reader's path and file limits, the checkout's existing ignore rules, and the existing per-excerpt and serialized output limits. An unavailable file, invalid or out-of-file range, or oversized result SHALL report a defined failure without source content.

#### Scenario: Reject invalid or unavailable source

- **WHEN** the path escapes the checkout, crosses a symlink, is ignored or cannot be read as eligible source, or the requested range is zero, reversed or outside the file
- **THEN** the response reports the corresponding failure and exposes no source bytes

#### Scenario: Reject an excerpt that exceeds its budget

- **WHEN** the exact requested slice exceeds the source excerpt cap or its serialized success result exceeds the caller's budget
- **THEN** the operation returns a bounded failure without emitting a partial excerpt

### Requirement: Return a verified connection for one fully contained click handler

A successful range read SHALL include one verified connection when the requested current TSX slice fully contains a single eligible click handler with an immutable receiver and a uniquely resolved active relative import and return. The CLI and MCP SHALL identify the handler, local binding, import and returned object with exact checkout-relative source coordinates. Binding, import and return evidence SHALL contain their exact source text.

#### Scenario: Cite the active Restart hook after an import retarget

- **GIVEN** the independently labeled original and edited Restart ranges and identical return source at line 116 in active and inactive hook paths
- **WHEN** a caller reads the captured range through either adapter with a 4,000-byte budget
- **THEN** the exact requested excerpt remains available with a verified connection to the active return and no inactive destination
- **AND** a same-server request after retargeting reports the new current destination while a separate worktree still reports its own target

#### Scenario: Withhold a relationship when its ownership cannot be established

- **GIVEN** a clipped handler, multiple click handlers, an unsupported receiver, an unresolved import or source that changed during verification
- **WHEN** a caller reads the range
- **THEN** the response omits the connection and applies the existing range-read rules to the current source

#### Scenario: Preserve the range at its earlier budget

- **GIVEN** a verified connection and a byte budget that fits the original range response alone
- **WHEN** the range is read through either adapter
- **THEN** the valid original range fits unchanged and the optional connection is omitted as a unit
