# exact-declaration Specification

## Purpose

Retrieve the exact current definition of a named declaration from a known literal file. This gives coding agents a source citation and a starting point for related code navigation.

## Requirements

### Requirement: Resolve an exact declaration in a known file

The CLI and MCP SHALL resolve a case-sensitive declared name in a literal checkout-relative path against current supported TypeScript and Python source. Successful results SHALL identify the declaration with the checkout-relative path, inclusive lines, half-open UTF-8 byte offsets and exact current source. Existing source access, coverage and response bounds SHALL apply.

#### Scenario: Retrieve a declaration from a literal route filename

- **GIVEN** `[id].ts` and `i.ts` both declare `load` and another eligible source file only mentions `load`
- **WHEN** a caller requests `load` from the literal path `[id].ts` through each adapter
- **THEN** both adapters return only the declaration in `[id].ts` with its exact current source coordinates and bytes

#### Scenario: Report multiple matching declarations

- **GIVEN** a supported readable file contains multiple declarations with the same requested name in different scopes
- **WHEN** a caller looks up that name in that file
- **THEN** each adapter reports multiple matches explicitly, and any returned source is bounded and tied to the exact declarations

#### Scenario: Resolve from the current worktree after an edit

- **GIVEN** two linked worktrees contain the same supported file
- **WHEN** the declaration in one checkout moves or is renamed and the lookup is repeated
- **THEN** each adapter returns current information from the requested checkout, including a complete miss for the old name after a supported rename

#### Scenario: Distinguish an unavailable source from a complete miss

- **GIVEN** an inaccessible, unsupported or unparsable file and a readable supported file with no matching declaration
- **WHEN** a caller requests the same name from each file
- **THEN** each adapter distinguishes unresolved coverage from a complete miss and omits invented source

### Requirement: Search for an exact symbol name across the checkout

CLI and MCP SHALL provide case-sensitive exact-name search over the existing supported TypeScript and Python declaration subsets. They SHALL return distinct declarations with deterministic checkout-relative source locations and apply the requested scope and existing source eligibility. The response SHALL disclose omissions due to row, byte or source limits. A bounded response SHALL distinguish incomplete coverage from a verified unique match.

#### Scenario: Choose between same-named definitions

- **GIVEN** two eligible TypeScript files declare the same name and another file only calls it
- **WHEN** a developer searches by exact name without supplying a file
- **THEN** both adapters identify both declarations, omit the call site and allow each location to be opened as current source

#### Scenario: Preserve ambiguity under a limit

- **GIVEN** two matching declarations and a limit that permits only one result
- **WHEN** either adapter returns a single row
- **THEN** the response discloses an omitted match

#### Scenario: Refresh a renamed declaration

- **GIVEN** linked checkouts with two matching declarations
- **WHEN** one declaration is renamed in one checkout
- **THEN** the new search excludes that match in the edited checkout and still finds it in the unchanged checkout

#### Scenario: Choose a Python method by its class

- **GIVEN** two eligible Python classes have same-named direct methods and a nested function uses the same name
- **WHEN** a caller searches by exact name across the checkout or looks it up in the literal file
- **THEN** both adapters identify the two direct methods by their respective classes and exact current source coordinates and withhold the nested function

### Requirement: Discover symbols by a partial name

CLI and MCP SHALL offer ranked search over the existing TypeScript and Python declaration scope. Case-sensitive exact names SHALL rank ahead of matches on ordered, case-normalized identifier words and prefixes. Equal scores SHALL be ordered by checkout-relative path and start byte. Existing exact declaration and lexical modes SHALL retain their behavior.

#### Scenario: Find relevant declarations before knowing the full name

- **GIVEN** eligible TypeScript and Python definitions match the `invoice exporter` name words and a file only calls one of those symbols
- **WHEN** a caller uses ranked symbol search in either adapter
- **THEN** the response returns the independently labelled definitions in stable order with exact current source, distinct locations and the Python owner

#### Scenario: Distinguish exact and nearby names

- **GIVEN** matching declarations have different names or equal names in distinct files
- **WHEN** the ranked caller searches by exact name or a distinctive partial name
- **THEN** exact names rank first, only matching declarations are returned and equally ranked definitions retain a stable order

### Requirement: Return bounded current evidence for ranked symbols

Ranked search SHALL return exact current declaration source and coordinates, with the owner when supported. Responses SHALL obey the existing row and byte limits and distinguish omitted results from incomplete coverage.

#### Scenario: Read current evidence after a linked edit

- **GIVEN** a selected definition moves or changes name in one linked checkout
- **WHEN** a caller repeats a ranked query on each checkout
- **THEN** each result reflects its current definition and respects the same row and byte budget

### Requirement: Select a TypeScript overload implementation

The CLI and MCP SHALL resolve one implementation with its exact current source coordinates and preserve each signature in the file outline for contiguous top-level TypeScript overload signatures followed by a single implementation with the same name and matching named-export or local form.

#### Scenario: Local or directly imported call

- **GIVEN** two exported signatures and one matching implementation with a single direct call locally or via a relative named import
- **WHEN** an agent selects the function by file and name
- **THEN** the lookup resolves the implementation once and the outline retains the signatures

#### Scenario: Separate bindings

- **GIVEN** two scopes each containing an independent implementation with the same name
- **WHEN** the agent selects only the file and name
- **THEN** the result does not select a unique implementation or combine evidence across bindings
