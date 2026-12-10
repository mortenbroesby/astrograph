# direct-callees Specification

## Purpose

Follow the direct calls in a selected function to verified current declarations, with exact call-site evidence and explicit unresolved relationships.

## Requirements

### Requirement: Traverse verified direct callees of a selected function

The existing public call hierarchy SHALL support a bounded, depth-one outgoing view for verified selections in supported JavaScript and TypeScript source. It SHALL return exact current call-site and destination source evidence for verified relationships and report unresolved or unsupported calls in the selected function. It SHALL preserve the incoming view and current source-access and analysis bounds.

#### Scenario: Resolve supported direct calls without confusing shadowed or nested calls

- **GIVEN** a selected function calls a local named declaration, an immutable alias and a relative named import while a nested function and an unrelated member also use those spellings
- **WHEN** a caller requests the selected function’s outgoing calls
- **THEN** the supported direct destinations and call sites have exact source evidence, calls owned by the nested function are excluded and the unresolved member call is reported without an invented destination

#### Scenario: Retarget an import in one checkout

- **GIVEN** linked checkouts with the same verified direct named import
- **WHEN** that import is changed to another eligible destination in one checkout and each is queried again
- **THEN** the edited result points only to the new destination and the other checkout still points to the original source

#### Scenario: Use the installed client for declaration and outgoing evidence

- **GIVEN** the installed Astrograph Codex launcher in a supported checkout
- **WHEN** the client looks up a known function declaration, then requests its outgoing relationships
- **THEN** both operations are available and their evidence corresponds to the current source in that checkout

### Requirement: Select outgoing calls by exact current declaration evidence

The existing MCP outgoing hierarchy SHALL accept exact declaration evidence produced for a verified returned member. The selection SHALL bind the requested checkout-relative function name and declaration span to current source. The hierarchy SHALL withhold outgoing evidence when exact selection is stale, invalid or outside the supported scope. Name-only selections SHALL retain existing behavior.

#### Scenario: Select a function that has a same-name peer

- **GIVEN** a verified returned member identifies one of two same-name functions in the same eligible file
- **WHEN** a caller supplies its exact current declaration evidence to the outgoing hierarchy
- **THEN** the result includes only outgoing calls owned by that selected declaration and reports their usual exact source evidence
- **AND** name-only selection of the ambiguous function still fails

#### Scenario: Reject stale selection after a same-length edit

- **GIVEN** exact declaration evidence for linked checkouts with identical selected source
- **WHEN** one checkout is edited without moving the selected declaration's byte boundaries
- **THEN** its older evidence is rejected, new evidence resolves the current outgoing calls, and selection in the original checkout remains correct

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
