## ADDED Requirements

### Requirement: Select candidates before spending proof budgets

JS/TS callers, callees, references and call impact SHALL share structural candidate discovery and live proof across enabled and disabled cache paths. Only verified bindings SHALL support an edge. Discovery SHALL retain possible consumers through supported aliases, named forwarding, relative and workspace imports. An unrelated importer with a provably different destination binding SHALL NOT displace a relevant consumer.

#### Scenario: An unrelated name in the same module

- **WHEN** sixteen or more early directories call a different export of the selected module and one later directory calls the target
- **THEN** incoming hierarchy, references and depth-one impact retain the exact target site in either filename order

#### Scenario: Genuine exhaustion

- **WHEN** relevant consumers exhaust a limit
- **THEN** results identify partial coverage and the limiting resource, retain only proved evidence and respect independent limits even if impact AST visits are uncapped

#### Scenario: Warm result after a change

- **WHEN** a caller, provider, configuration, export or alias changes after preparation
- **THEN** indexed and live queries agree on current verified sites, unresolved evidence and ordering within equivalent available work
- **AND** stale evidence cannot be delivered as current

### Requirement: Preserve anonymous invocation sites without inventing callers

Hierarchy and impact SHALL identify supported direct identifier invocations inside anonymous callbacks, including callbacks passed as arguments or stored as object properties. Results SHALL separate those sites and lexical context from verified direct named callers and routes. References SHALL include non-invoking uses independently.

#### Scenario: Callback invocation and lexical owner

- **WHEN** an anonymous callback calls a verified binding inside a named declaration
- **THEN** the exact invocation and callback boundary are available with any enclosing name labeled as context
- **AND** lexical containment alone adds no direct named edge or transitive impact hop

#### Scenario: Passing a value or shadowing a name

- **WHEN** code passes the selected binding as a value and a nested parameter shadows its spelling
- **THEN** the value read is a reference only and the shadowed call produces no site for the selected binding

#### Scenario: Small response budget

- **WHEN** verified sites and named routes cannot all fit
- **THEN** delivery respects the byte bound, preserves whole evidence units and discloses omitted coverage
