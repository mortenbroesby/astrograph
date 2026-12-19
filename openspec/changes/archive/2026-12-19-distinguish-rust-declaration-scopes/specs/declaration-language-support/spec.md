## MODIFIED Requirements

### Requirement: Discover Rust items and inherent methods

For eligible Rust files the engine SHALL discover file-level functions, structs and enums, direct trait method signatures and default methods, inherent and trait implementation methods, and named functions directly inside supported function and method bodies. Owners SHALL include simple local names with generic arguments. Results SHALL distinguish scope and position, including both trait and implementing type.

#### Scenario: Avoid unsupported ownership claims

- **GIVEN** inline modules, macro-generated items, expression blocks and qualified or complex implementation owners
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
