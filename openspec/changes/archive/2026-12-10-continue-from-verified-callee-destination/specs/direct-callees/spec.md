## ADDED Requirements

### Requirement: Continue outgoing navigation from an exact verified callee

The outgoing hierarchy SHALL expose a reusable current declaration selection when a verified destination can be represented within the supported exact selection and response limits. The CLI and MCP SHALL accept that selection for another outgoing lookup. The selection SHALL bind the destination's name and half-open byte range to the active checkout and current source.

#### Scenario: Continue through one of two same-name callees

- **GIVEN** a verified outgoing call identifies one of two functions with the same name
- **WHEN** the developer uses the selection from that destination in another outgoing lookup
- **THEN** the result returns exact evidence for the selected function's calls and destinations

#### Scenario: Reject a saved callee selection after an edit

- **GIVEN** a verified callee selection obtained before a destination edit
- **WHEN** that selection is used against the edited checkout
- **THEN** the lookup withholds outgoing callees for the stale selection
- **AND** a new verified selection follows the edited destination

#### Scenario: Preserve the previously fitting call evidence

- **GIVEN** a verified outgoing response whose exact source evidence fits the current adapter limit
- **WHEN** adding reusable destination selections would exceed that limit
- **THEN** the adapter omits those optional selections and returns the verified evidence at the original limit
