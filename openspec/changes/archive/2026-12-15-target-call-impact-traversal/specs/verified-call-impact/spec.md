## ADDED Requirements

### Requirement: Spend impact visits on relationship analysis

Call impact SHALL retain the four million AST visit default and skip redundant relationship passes for syntax proven inert while retaining current-source validation and exact supported routes.

#### Scenario: Inert files precede or follow a real caller

- **GIVEN** a target and one direct caller plus 1,600 TypeScript files each containing an empty export and 600 numeric constants
- **WHEN** only the caller filename changes from sorting after the distractions to sorting before them
- **THEN** both default queries finish the supported search with the same exact call and corresponding live caller identity

#### Scenario: A binding uses another spelling

- **WHEN** an alias calls the selected target and another function calls that caller
- **THEN** the supported direct and upstream routes retain their exact evidence even when the target spelling is absent from the upstream file

### Requirement: Select an AST visit policy per impact request

Call impact SHALL accept CLI `--unlimited-ast-visits` and MCP boolean `unlimited_ast_visits` to remove only the AST visit limit for that request. It SHALL disclose the active policy, reject invalid types and retain independent bounds and partial coverage reporting.

#### Scenario: Meaningful work consumes the default

- **GIVEN** a supported caller beyond the usual AST visit limit within all independent bounds
- **WHEN** the developer retries a partial default result with unlimited AST visits
- **THEN** the retry finds the caller and subsequent omitted or false requests again report visit exhaustion and partial coverage

#### Scenario: Other limits still apply

- **WHEN** an uncapped visit query exceeds the eligible file or result byte limit
- **THEN** the result reports incomplete coverage and contains only whole verified routes within the response budget
