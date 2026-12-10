## ADDED Requirements

### Requirement: Discover verified direct callees from an exact CLI declaration selection

The direct CLI SHALL accept a supported source-bound declaration ID for verified direct callee discovery in the active checkout. It SHALL use the same source identity, relationship verification and bounds as the existing direct callee lookup.

#### Scenario: An exact CLI handler member identifies an active helper call

- **WHEN** a caller supplies the current exact declaration ID returned by the source reader
- **THEN** the CLI returns verified direct call sites and destinations for that declaration with exact coordinates

#### Scenario: A declaration ID becomes stale after an edit

- **WHEN** the current declaration identity differs from the exact selected ID
- **THEN** the CLI rejects the stale selection and withholds destinations
