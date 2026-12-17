# verified-call-impact delta

## ADDED Requirements

### Requirement: Verify callers of an overloaded TypeScript function

The CLI and MCP SHALL verify supported direct calls to the single implementation under existing coverage and safety rules for contiguous same-name TypeScript overload signatures followed by one implementation in the same scope with matching export form.

#### Scenario: Local or directly imported call

- **GIVEN** two exported signatures and one matching implementation with a single direct call locally or via a relative named import
- **WHEN** an agent selects the function by file and name
- **THEN** the sole caller is verified once with its call site

#### Scenario: Separate bindings

- **GIVEN** two scopes each containing an independent implementation with the same name
- **WHEN** the agent selects only the file and name
- **THEN** the result does not select a unique implementation or combine evidence across bindings
