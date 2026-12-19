# declaration-language-support Specification

## Purpose

Make declaration coverage independently verifiable for each language and dialect used by Astrograph's navigation tools.

## Requirements

### Requirement: Register declaration rules by language and dialect

The declaration engine SHALL extract named declarations from registered grammar and rule sets. A registration SHALL be independently verifiable through the shared engine without editing the engine or the public adapters.

#### Scenario: Exercise an additional grammar

- **GIVEN** a test-only registration with its own grammar and declaration rules
- **WHEN** the shared engine processes valid original source for that registration
- **THEN** it returns the independently expected declaration names, kinds, applicable ownership and exact spans
- **AND** production routing exposes the existing supported dialects

#### Scenario: Reject invalid registration during verification

- **GIVEN** test registration with a query that references a nonexistent field or node kind in its pinned grammar
- **WHEN** registration is verified
- **THEN** verification fails and identifies the incompatible grammar or query before publication

### Requirement: Preserve declaration evidence through engine migration

Registered rules SHALL supply the existing declaration evidence for JavaScript, TypeScript and Python in the tools and dialects that already support them.

#### Scenario: Project shared evidence through each navigation tool

- **GIVEN** original source with shared declarations and declarations with tool-specific visibility
- **WHEN** users look up and search exact names or outline the file or directory through CLI and MCP
- **THEN** each supported result preserves the tool's existing scope, ordering, applicable ownership, exact coordinates, budgets and coverage

#### Scenario: Refresh a same-size edit across linked worktrees

- **GIVEN** warm declaration data for two linked worktrees and a same-size edit to one of them
- **WHEN** users repeat declaration navigation after the edit
- **THEN** both adapters use the current source for the requested worktree and agree with a cold run

#### Scenario: Distinguish invalid source from an empty result

- **GIVEN** a supported file with invalid syntax that the parser can recover from and a supported valid file with no matching declarations
- **WHEN** users request declaration evidence
- **THEN** each tool preserves its existing distinction between unresolved or partial coverage and a complete result

### Requirement: Discover syntactic C# classes and class methods

For registered C# source, exact declaration search, named-file lookup and file outline SHALL share class and direct class method extraction through CLI and MCP. Results SHALL preserve source names, owning class where applicable, exact source coordinates and existing response limits. Coverage describes the registered syntactic subset.

#### Scenario: Open a named method in a catalog API class

- **GIVEN** a C# file with a catalog API class and a named handler method
- **WHEN** a caller searches the method, looks it up in the file or outlines the file
- **THEN** the method can be distinguished by its class and current exact source span
- **AND** a bounded source read can reopen the corresponding lines

#### Scenario: Locate a method larger than the excerpt limit

- **GIVEN** a class method that exceeds the existing excerpt limit
- **WHEN** a caller searches or looks up its name and outlines the file
- **THEN** declaration search and lookup preserve their omission and coverage semantics
- **AND** the outline gives the current method coordinates and a bounded read opens the selected lines

#### Scenario: Preserve ambiguity and partial coverage

- **GIVEN** same-name methods and a separate C# file with invalid syntax
- **WHEN** a caller looks for the name and examines coverage
- **THEN** distinct declaration matches remain distinguishable by ownership or coordinates
- **AND** invalid source is reported with incomplete coverage

#### Scenario: Refresh a same-size rename in one linked worktree

- **GIVEN** prepared declaration records for two linked worktrees
- **WHEN** the method name changes to a same-length name in one worktree
- **THEN** the edited worktree matches its cold discovery result
- **AND** the original worktree still returns its own current declaration and source

### Requirement: Load a verified local grammar set

An installed Astrograph build SHALL resolve each advertised declaration dialect from reviewed local assets without a network request or loading code supplied by the checkout. The build SHALL verify grammar compatibility, required fields and extraction rules for every advertised registration before publication.

#### Scenario: First request on an offline machine

- **GIVEN** an installed binary with empty user caches and network access disabled
- **WHEN** a caller opens one file for each advertised dialect in a mixed checkout
- **THEN** each supported operation returns its independently expected evidence
- **AND** an unrelated grammar file placed in the checkout cannot affect the results

#### Scenario: A registration cannot initialise

- **GIVEN** a test build with one incompatible grammar or missing required field
- **WHEN** registration verification runs
- **THEN** verification identifies the failing registration and prevents promotion
- **AND** a runtime fault injected for that language yields unavailable or incomplete evidence without hiding healthy registrations or caching a complete empty result

### Requirement: Share checked declaration evidence across operations

Ordinary language registration SHALL require no walker, cache schema or adapter edits. Zig first and Rust second SHALL route through explicit dialect identities, the shared lazy grammar provider and walker, and the existing declaration operations. The shared walk and specialised extractors SHALL produce checked source spans and explicit coverage before projection. Existing tool-specific visibility SHALL remain intact for JS, TS, Python and C#.

#### Scenario: A test language is onboarded

- **GIVEN** a private registration with named declarations and nested scopes
- **WHEN** a verifier exercises shared traversal and the supported public operations in a test build
- **THEN** each declared operation agrees with independent labels for names, owners, kinds where exposed, ordering and coordinates
- **AND** a malformed span, invalid owner or interrupted walk cannot yield complete evidence

#### Scenario: Migration preserves intentional differences

- **WHEN** a TypeScript file contains a type alias visible in exact search but excluded from its outline
- **THEN** search returns the exact alias and outline retains its existing scope
- **AND** an unsupported relationship stays unsupported even if the declaration is discoverable

### Requirement: Discover Zig file-level functions, types and methods

For eligible Zig files the engine SHALL expose top-level named functions, direct top-level const bindings to struct, union or enum expressions and named functions directly inside those containers as methods. Method owners SHALL identify the containing binding. Local declarations and test blocks SHALL be excluded.

#### Scenario: Containers share a method name

- **GIVEN** a Zig file with a top-level named function, const-bound struct and union containers with same-named methods, a const-bound enum, a shadowing local type and a test block
- **WHEN** a caller outlines the file and searches for the method name
- **THEN** the supported file items appear in source order and the methods have distinct locations and the expected owner names
- **AND** opening either method returns its independently labelled original bytes
- **AND** the local type and test block are absent

#### Scenario: A malformed Zig file cannot report complete absence

- **GIVEN** an eligible Zig file containing malformed syntax
- **WHEN** a caller outlines the file or searches its declarations
- **THEN** the result exposes invalid or incomplete evidence according to the operation
- **AND** the file cannot yield a cached complete empty result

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

### Requirement: Reopen Zig and Rust evidence in a mixed checkout

Zig and Rust declarations SHALL support CLI and MCP file and directory outlines, exact lookup, exact and ranked search, index preparation and MCP selections. Each operation SHALL preserve its existing deterministic ordering, source limits and omission semantics. Selection reads SHALL validate current checkout identity and original bytes.

#### Scenario: Search under a tight budget

- **GIVEN** matching declarations in several languages with multibyte text and CRLF before the declarations
- **WHEN** the caller limits rows or bytes and then scopes the search to one file
- **THEN** the first response reports omissions and retains only whole results
- **AND** the scoped result reopens at independently labelled UTF-8 byte offsets and inclusive lines

#### Scenario: Upgrade and edit without restarting the server

- **GIVEN** a predecessor cache and two linked worktrees with identical initial files
- **WHEN** a caller prepares the new index, selects a declaration and makes a same-size edit in just one worktree
- **THEN** the edited selection is stale without an excerpt and a new lookup returns the edited bytes
- **AND** the untouched worktree still returns its original source and both agree with uncached reads

#### Scenario: Failures are distinguishable from absence

- **WHEN** a supported empty file, malformed file, unavailable file and unsupported extension are outlined separately
- **THEN** only the supported empty file produces complete zero-row evidence
- **AND** an incomplete checkout search cannot imply a unique match
