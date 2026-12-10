# direct-cli-retrieval Specification

## Purpose

Agents can search a checkout, locate occurrences and follow local imports directly from a shell with bounded, machine-readable results.

## Requirements

### Requirement: Direct agent retrieval
The native binary SHALL offer discoverable one-shot search, scoped occurrence and local import commands using shared retrieval logic.

#### Scenario: Follow an import after finding its use
- **WHEN** an agent runs search, occurrences and follow-import from the selected checkout
- **THEN** each invocation emits JSON containing current source evidence or a defined empty or unresolved outcome

#### Scenario: Reject invalid input
- **WHEN** a caller supplies invalid arguments
- **THEN** the command exits nonzero with a diagnostic on stderr and empty stdout

### Requirement: Discover verified direct callees from an exact CLI declaration selection

The direct CLI SHALL accept a supported source-bound declaration ID for verified direct callee discovery in the active checkout. It SHALL use the same source identity, relationship verification and bounds as the existing direct callee lookup.

#### Scenario: An exact CLI handler member identifies an active helper call

- **WHEN** a caller supplies the current exact declaration ID returned by the source reader
- **THEN** the CLI returns verified direct call sites and destinations for that declaration with exact coordinates

#### Scenario: A declaration ID becomes stale after an edit

- **WHEN** the current declaration identity differs from the exact selected ID
- **THEN** the CLI rejects the stale selection and withholds destinations
