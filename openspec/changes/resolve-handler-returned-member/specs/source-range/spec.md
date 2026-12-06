## ADDED Requirements

### Requirement: Show the verified implementation of a directly called returned member

When a verified handler directly calls a static member of its verified factory receiver, Astrograph SHALL supply an optional exact declaration target if the active returned property resolves to one local function declaration. The target SHALL identify the member, the declared name, the checkout-relative path and exact source coordinates.

#### Scenario: Open the function called by Restart

- **GIVEN** independently traced original and retargeted Restart variants with the same returned member name
- **WHEN** a caller reads the range containing the Restart click handler
- **THEN** the target identifies the actual declaration in its active hook and allows the caller to reopen the exact definition
- **AND** the existing call hierarchy can verify the supported `release` edge when supplied the exact active function identity

#### Scenario: Withhold an unverified target

- **GIVEN** the member is computed, its returned reference is ambiguous or has been reassigned, or the handler only reads the member
- **WHEN** a caller reads its source range
- **THEN** it receives no guessed declaration target

#### Scenario: Preserve the existing handler connection under a tight budget

- **WHEN** a budget fits the previous exact connection but cannot also carry the member target
- **THEN** the adapter retains the exact source and previous connection within the output limit
