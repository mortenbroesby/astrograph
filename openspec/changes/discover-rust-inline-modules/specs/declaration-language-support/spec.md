## MODIFIED Requirements

### Requirement: Discover Rust items and inherent methods

At file scope and recursively in inline Rust modules, the engine SHALL discover functions, structs, enums, trait method signatures and defaults, inherent and trait implementation methods, and functions directly inside supported function and method bodies. Results SHALL retain source order, shared bounds, position and nearest owner including the trait and implementing type for simple generic owners.

#### Scenario: Avoid unsupported ownership claims

- **GIVEN** external module declarations, macro-generated items, expression blocks and qualified or complex implementation owners
- **WHEN** a caller requests their contents
- **THEN** the engine excludes these unsupported declarations

#### Scenario: Several implementations share a method name

- **GIVEN** inherent methods on two types, a same-named trait implementation and a macro invocation
- **WHEN** the caller requests the name
- **THEN** the two inherent methods and the trait implementation are separately selectable with their owners
- **AND** implied generated items are absent

#### Scenario: A local function shares the trait method name

- **GIVEN** a trait signature, its implementation, an inherent method and a function directly inside another file-level function with one shared name
- **WHEN** the caller looks up that name
- **THEN** the answer is ambiguous with four exact source spans in file order
- **AND** after swapping implementation blocks a previous selection cannot silently resolve to the other method

#### Scenario: Structural matching respects the source boundary

- **GIVEN** a valid Rust method preceded by an ast-grep lint suppression comment
- **WHEN** a caller searches cold or from prepared data
- **THEN** both searches retain the method with the same original byte coordinates
- **AND** exhaustion of the structural visit budget reports incomplete coverage even on a name miss

#### Scenario: A test and its implementation share a name

- **GIVEN** a file function and same-name functions in sibling and nested inline modules
- **WHEN** a caller looks up the name cold or from prepared records
- **THEN** the result exposes each location in file order with the nearest owner and original bytes
- **AND** a previous selection becomes stale when the module bodies exchange positions
