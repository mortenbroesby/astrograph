## ADDED Requirements

### Requirement: Verify TypeScript workspace references

CLI and MCP SHALL resolve supported named imports through unique local workspace members with declared dependencies and explicit literal TypeScript subpath exports. They SHALL distinguish source workspace proof from installed resolution, validate current manifests and target bytes and retain exact identifier evidence.

#### Scenario: Source-only workspace

- **WHEN** the two Frontend Lab Canvas TV consumers import focusKey from the declared demo-kit focus export with no dependency installation
- **THEN** both consumer identifiers and the relative test use resolve to the selected declaration on indexed and live paths
- **AND** the response does not claim runtime module resolution

#### Scenario: Ambiguity or retargeting

- **WHEN** a competing installation, duplicate member, escaping link, unsupported condition or changed export invalidates the proof
- **THEN** the old edge is withheld and the affected uncertainty is reported or the new destination is verified
