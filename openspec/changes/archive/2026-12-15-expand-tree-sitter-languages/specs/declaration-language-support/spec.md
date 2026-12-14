## ADDED Requirements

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

For eligible Rust files the engine SHALL expose file-level named functions, structs, enums and methods directly in inherent implementations for simple local type names including generic arguments. It SHALL distinguish methods by owner and position. Trait implementations, inline module contents, nested functions and macro-generated items SHALL be outside this initial scope.

#### Scenario: Several implementations share a method name

- **GIVEN** inherent methods on two types, a same-named trait implementation and a macro invocation
- **WHEN** the caller requests the name
- **THEN** the two inherent methods are separately selectable with their owners
- **AND** the trait method and any implied generated item are absent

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
