# changed-symbols Specification

## Purpose

Show which supported TypeScript and Python functions or direct Python methods changed between the local committed and current versions of a tracked source file. Return exact coordinates and source for each applicable version and disclose ambiguous or omitted evidence.

## Requirements

### Requirement: Compare named declarations after a local edit

Astrograph SHALL compare supported named functions and direct Python methods in one regular tracked file between the active checkout's local committed HEAD and live source. Changed declarations SHALL carry exact evidence from the source versions in which they appear.

#### Scenario: An edit modifies a method and renames a function

- **WHEN** a supported declaration is modified or a name is added or removed
- **THEN** the result identifies those changes by file, symbol name and owner where available, with before and after source as applicable
- **AND** an unchanged same-named method in another class is excluded

#### Scenario: Only coordinates move

- **WHEN** an edit moves a declaration without changing its source bytes
- **THEN** the comparison reports no change for that declaration

#### Scenario: Evidence prevents a verified comparison

- **WHEN** a source cannot be verified or an ambiguous declaration or budget prevents complete coverage
- **THEN** the comparison discloses the gap and only returns supported, whole evidence rows
