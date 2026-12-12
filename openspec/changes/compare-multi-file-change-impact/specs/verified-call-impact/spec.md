## ADDED Requirements

### Requirement: Compare the impact of multiple changed implementations

The CLI and MCP SHALL identify supported named JS/TS implementations changed across eligible files in the active checkout and report verified upstream calls for each available version. The historical observations SHALL use one pinned commit. The live observations SHALL be revalidated before publication. Source, eligibility, relationship and response bounds SHALL produce explicit partial coverage when they limit the result.

#### Scenario: An edit changes more than one implementation

- **WHEN** two eligible functions in different files change in the active checkout
- **THEN** the result identifies both changed functions with exact versioned declaration evidence and verified direct and second-hop call routes within the supported subset

#### Scenario: The live edit removes a caller

- **WHEN** a verified committed route no longer exists in the live checkout
- **THEN** the result retains the committed route and its exact call evidence and omits the route from the live side
- **AND** unrelated same-name declarations are excluded

#### Scenario: The source or response becomes incomplete

- **WHEN** any supported evidence cannot be verified in its source version or the response budget omits a result
- **THEN** the result reports partial coverage and withholds unverified evidence or truncated routes
