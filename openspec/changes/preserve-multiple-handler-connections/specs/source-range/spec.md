## MODIFIED Requirements

### Requirement: Return a verified connection for one fully contained click handler

A successful TSX range read SHALL return one source-ordered collection of independently verified connections for the fully contained click handlers it analyzes. Each CLI and MCP entry SHALL identify its handler, immutable receiver binding, active relative import and return with exact checkout-relative coordinates. The binding, import and return SHALL include exact source text.

#### Scenario: Cite the active Restart hook after an import retarget

- **GIVEN** independently labeled original and edited Restart ranges and identical return source at line 116 in active and inactive hook paths
- **WHEN** a caller reads original lines 96–150 and edited lines 105–155 through either adapter with a 4,000-byte budget
- **THEN** the exact requested excerpt remains available with a verified connection from its own Restart handler to the active return and no inactive destination
- **AND** a same-server request after retargeting reports the new current destination while a separate worktree still reports its own target

#### Scenario: Keep verified adjacent handlers independent

- **GIVEN** two eligible fully contained handlers with different current destinations, and a clipped or unsupported neighbor
- **WHEN** the range is read through either adapter
- **THEN** the two verified handlers retain their own exact coordinates and destinations in source order
- **AND** the clipped or unsupported neighbor appears only as part of the original excerpt

#### Scenario: Withhold a relationship when its ownership cannot be established

- **GIVEN** a clipped handler, an unsupported or mutated receiver, an unresolved import or source that changed during verification
- **WHEN** a caller reads the range
- **THEN** the response omits that connection and applies the existing range-read rules to the current source

#### Scenario: Bound optional handler analysis

- **GIVEN** more than six fully contained click attributes in the requested range
- **WHEN** the range is read through either adapter
- **THEN** the response considers at most the first six attributes in source order for optional connections and preserves the exact requested source

#### Scenario: Preserve the range at its earlier budget

- **GIVEN** independently verified connections and a budget that fits only part of their connected evidence
- **WHEN** the range is read through either adapter
- **THEN** the response preserves the exact original range and a deterministic source-ordered prefix of whole connections within the budget
- **AND** a budget that fits only the original response returns that response unchanged
