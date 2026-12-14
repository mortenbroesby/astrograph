## ADDED Requirements

### Requirement: Recover callers across unrelated imports and one named re-export

CLI and MCP SHALL verify direct and single explicit relative named re-export callers under unrelated importer pressure, within the shared analysis limits.

#### Scenario: A hook has two call routes

- **GIVEN** sixteen earlier directories import an unrelated function and two consumers call the hook directly and through a verified index module respectively
- **WHEN** the developer inspects two hops of impact
- **THEN** both callers and a differently named caller of a caller have exact current route evidence
- **AND** callback reads, ambiguous destinations and stale routes are excluded

#### Scenario: Impact cannot finish

- **WHEN** relevant importers exhaust the allowed work
- **THEN** coverage is partial with a concrete reason and a next step to inspect scoped source
