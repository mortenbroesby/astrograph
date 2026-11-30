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
