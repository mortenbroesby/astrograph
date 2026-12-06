## ADDED Requirements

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
