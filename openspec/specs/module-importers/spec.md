# module-importers Specification

## Purpose

Find which files directly import a selected module in the active checkout. Give an agent exact import evidence and disclose where resolution or scan limits prevent a complete answer.

## Requirements

### Requirement: Verified incoming imports of a current module

Astrograph SHALL provide bounded direct importer evidence for a literal current checkout-relative module through CLI and MCP. In supported static relative named TypeScript imports, each returned statement SHALL have a uniquely verified destination equal to the selected module and an exact source span for its specifier.

#### Scenario: An importing file has no use of its named binding

- **WHEN** an eligible source file declares a supported import from the selected module
- **THEN** its dependency is reported with exact source evidence even if it has no subsequent reference to the imported binding

#### Scenario: A linked checkout retargets an import

- **WHEN** one linked checkout changes the destination to a different file with the same exports
- **THEN** the former dependency disappears only from that checkout's report for the original target

#### Scenario: Resolution or output limits prevent a complete result

- **WHEN** an import cannot be uniquely verified or a discovery, source or response bound applies
- **THEN** the response discloses the limit or uncertainty and returns only verified whole rows

### Requirement: Find direct importers through verified local workspace exports

For a supported installed local workspace package export, the module importer lookup SHALL return direct static named import statements, including unused bindings, with exact import specifier and manifest source evidence. Each reported destination SHALL reflect the current checkout and the existing verified literal package export rules.

#### Scenario: An installed workspace export retargets

- **WHEN** a literal workspace export changes to another existing module in one linked checkout
- **THEN** the named imports appear on the new target, the old package edge disappears, and the untouched checkout retains its original edge

#### Scenario: Evidence is unresolved or exceeds the response limit

- **WHEN** a workspace edge cannot be verified or its complete evidence does not fit
- **THEN** the lookup withholds that row, reports the applicable uncertainty or omission, and retains the deterministic prefix of fully evidenced rows
