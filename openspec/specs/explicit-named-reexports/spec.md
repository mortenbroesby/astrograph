# explicit-named-reexports Specification

## Purpose

Follow one explicit relative named re-export to a verified current TypeScript function. Preserve exact origin, intermediate and destination evidence and disclose unsupported or ambiguous routes.

## Requirements

### Requirement: Follow one explicit relative named re-export

Astrograph SHALL resolve a verified TypeScript named import and direct call through one unique explicit relative named re-export. Verified output SHALL identify the originating import or call, intermediate export and final declaration with exact current source evidence.

#### Scenario: An alias is exported and imported through an intermediate module

- **WHEN** a named binding reaches a uniquely identified function through one explicit relative re-export
- **THEN** import following and verified direct callees present the final named declaration with evidence from the intermediate module

#### Scenario: An intermediate export is retargeted in one linked checkout

- **WHEN** an edit changes only the intermediate export's relative destination
- **THEN** each checkout reports the destination verified from its own source

#### Scenario: The intermediate binding cannot be verified

- **WHEN** a binding is shadowed, ambiguous, unsupported or beyond the supported intermediate hop
- **THEN** the result discloses uncertainty and avoids claiming a final declaration
