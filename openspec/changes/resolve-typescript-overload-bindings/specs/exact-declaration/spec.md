# exact-declaration delta

## ADDED Requirements

### Requirement: Select a TypeScript overload implementation

The CLI and MCP SHALL resolve one implementation with its exact current source coordinates and preserve each signature in the file outline for contiguous same-name TypeScript overload signatures followed by one implementation in the same scope with matching export form.

#### Scenario: Local or directly imported call

- **GIVEN** two exported signatures and one matching implementation with a single direct call locally or via a relative named import
- **WHEN** an agent selects the function by file and name
- **THEN** the lookup resolves the implementation once and the outline retains the signatures

#### Scenario: Separate bindings

- **GIVEN** two scopes each containing an independent implementation with the same name
- **WHEN** the agent selects only the file and name
- **THEN** the result does not select a unique implementation or combine evidence across bindings
