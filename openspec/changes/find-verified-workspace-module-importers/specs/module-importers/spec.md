## ADDED Requirements

### Requirement: Find direct importers through verified local workspace exports

For a supported installed local workspace package export, the module importer lookup SHALL return direct static named import statements, including unused bindings, with exact import specifier and manifest source evidence. Each reported destination SHALL reflect the current checkout and the existing verified literal package export rules.

#### Scenario: An installed workspace export retargets

- **WHEN** a literal workspace export changes to another existing module in one linked checkout
- **THEN** the named imports appear on the new target, the old package edge disappears, and the untouched checkout retains its original edge

#### Scenario: Evidence is unresolved or exceeds the response limit

- **WHEN** a workspace edge cannot be verified or its complete evidence does not fit
- **THEN** the lookup withholds that row, reports the applicable uncertainty or omission, and retains the deterministic prefix of fully evidenced rows
