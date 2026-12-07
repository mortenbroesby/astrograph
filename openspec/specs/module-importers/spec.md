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
