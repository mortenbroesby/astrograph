# semantic-references delta

## ADDED Requirements

### Requirement: Select an overloaded TypeScript binding

The CLI and MCP SHALL select the implementation as binding owner and exclude declaration tokens from references for contiguous same-name TypeScript overload signatures followed by one implementation in the same scope with matching export form.

#### Scenario: Local or directly imported call

- **GIVEN** two exported signatures and one matching implementation with a single direct call locally or via a relative named import
- **WHEN** an agent selects the function by file and name
- **THEN** the sole call identifier is returned once with exact current source evidence

#### Scenario: Separate bindings

- **GIVEN** two scopes each containing an independent implementation with the same name
- **WHEN** the agent selects only the file and name
- **THEN** the result does not select a unique implementation or combine evidence across bindings
