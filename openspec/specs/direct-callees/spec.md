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
