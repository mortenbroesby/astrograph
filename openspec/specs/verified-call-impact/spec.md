# verified-call-impact Specification

## Purpose

Find functions that reach a selected JavaScript or TypeScript declaration within two verified call hops, and open the exact current evidence for each route.

## Requirements

### Requirement: Discover upstream callers of a selected function

Astrograph SHALL resolve the selected function to an exact live declaration and return supported callers within one or two direct call hops through equivalent CLI and MCP operations. It SHALL return one shortest route per caller in deterministic order. Each returned route SHALL include the exact current caller declaration, call site, and destination declaration for each hop. It SHALL distinguish declarations by identity in the active checkout.

#### Scenario: Discover a caller of a caller

- **GIVEN** a selected target with a direct caller and a second function that calls that caller, with a cycle in the reachable code
- **WHEN** a developer requests call impact at depth two
- **THEN** the direct and second-hop functions each appear once with their shortest exact routes, and the target does not appear as its own impact row

#### Scenario: Verify the active target after an edit

- **GIVEN** a linked checkout with an import retargeted between byte-identical same-name declarations and an unchanged linked checkout
- **WHEN** the developer queries each candidate declaration using the already running server in its own checkout
- **THEN** upstream callers follow the live import, the other checkout retains its original callers, and same-name decoys supply no routes

### Requirement: Bound impact claims and source evidence

Astrograph SHALL apply shared eligible-file, source, analysis and serialized response limits. It SHALL distinguish incomplete coverage from an exhausted supported search, report unsupported or unresolved relationships explicitly, and publish no clipped route as verified evidence. Prior direct caller, callee, reference, and path operations SHALL preserve their established behavior.

#### Scenario: Preserve usable evidence at a response boundary

- **GIVEN** a response budget too small for every complete caller route
- **WHEN** the developer requests call impact
- **THEN** every returned route remains complete and the result reports incomplete coverage within the requested budget

### Requirement: Find affected callers through verified workspace exports

Impact lookup SHALL include direct and supported upstream calls through verified literal installed workspace exports. Each workspace hop SHALL include exact call, declaration and manifest evidence for the current checkout. It SHALL preserve the existing bounded path and ordering rules.

#### Scenario: An installed workspace export retargets

- **WHEN** a supported literal package export moves to another definition in one linked checkout
- **THEN** its verified direct and upstream callers appear for the new target, the stale package route disappears there, and the untouched checkout retains its original route

#### Scenario: Workspace caller evidence is unsupported or truncated

- **WHEN** a workspace hop cannot be verified or its complete path cannot fit
- **THEN** the lookup withholds that path and reports applicable uncertainty or omissions

### Requirement: Compare the impact of multiple changed implementations

The CLI and MCP SHALL identify supported named JS/TS implementations changed across eligible files in the active checkout and report verified upstream calls for each available version. The historical observations SHALL use one pinned commit. The live observations SHALL be revalidated before publication. Source, eligibility, relationship and response bounds SHALL produce explicit partial coverage when they limit the result.

#### Scenario: An edit changes more than one implementation

- **WHEN** two eligible functions in different files change in the active checkout
- **THEN** the result identifies both changed functions with exact versioned declaration evidence and verified direct and second-hop call routes within the supported subset

#### Scenario: The live edit removes a caller

- **WHEN** a verified committed route no longer exists in the live checkout
- **THEN** the result retains the committed route and its exact call evidence and omits the route from the live side
- **AND** unrelated same-name declarations are excluded

#### Scenario: The source or response becomes incomplete

- **WHEN** any supported evidence cannot be verified in its source version or the response budget omits a result
- **THEN** the result reports partial coverage and withholds unverified evidence or truncated routes

### Requirement: Recover callers across unrelated imports and one named re-export

CLI and MCP SHALL verify direct and single explicit relative named re-export callers under unrelated importer pressure, within the shared analysis limits.

#### Scenario: A hook has two call routes

- **GIVEN** sixteen earlier directories import an unrelated function and two consumers call the hook directly and through a verified index module respectively
- **WHEN** the developer inspects two hops of impact
- **THEN** both callers and a differently named caller of a caller have exact current route evidence
- **AND** callback reads, ambiguous destinations and stale routes are excluded

#### Scenario: Impact cannot finish

- **WHEN** relevant importers exhaust the allowed work
- **THEN** coverage is partial with a concrete reason and a next step to inspect scoped source

### Requirement: Spend impact visits on relationship analysis

Call impact SHALL use a default of 16 million AST visits per request and skip redundant relationship passes for syntax proven inert while retaining current-source validation and exact supported routes.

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

### Requirement: Verify callers of an overloaded TypeScript function

The CLI and MCP SHALL verify supported direct calls to the single implementation under existing coverage and safety rules for contiguous top-level TypeScript overload signatures followed by a single implementation with the same name and matching named-export or local form.

#### Scenario: Local or directly imported call

- **GIVEN** two exported signatures and one matching implementation with a single direct call locally or via a relative named import
- **WHEN** an agent selects the function by file and name
- **THEN** the sole caller is verified once with its call site

#### Scenario: Separate bindings

- **GIVEN** two scopes each containing an independent implementation with the same name
- **WHEN** the agent selects only the file and name
- **THEN** the result does not select a unique implementation or combine evidence across bindings

### Requirement: Explain an incomplete caller search

CLI and MCP SHALL distinguish a complete search with no supported caller from a search interrupted during syntax analysis. An interrupted query SHALL identify the unfinished phase or scope, preserve current verified routes within response limits and offer a concrete next step that requires no limit adjustment. Each adapter SHALL distinguish this interruption from omitted output even when both occur.

#### Scenario: An uncalled target
- **WHEN** the supported search finishes for an uncalled function
- **THEN** it returns complete status, supported subset coverage and no callers

#### Scenario: Discovery stops before a caller is verified
- **WHEN** syntax analysis stops before verifying a known caller
- **THEN** the empty result reports incomplete status, partial coverage and unfinished analysis with a way to narrow the investigation
- **AND** analysis of the same fixture with sufficient capacity returns that caller

#### Scenario: Discovery stops after a caller is verified
- **WHEN** later syntax analysis stops after a local caller is verified
- **THEN** the result retains the exact current route with partial coverage when it fits
- **AND** a response too small for that route conveys both unfinished analysis and output omission without clipping the route

### Requirement: Return useful evidence on incomplete discovery

Public JS/TS caller hierarchy, references and impact SHALL spend up to 16 million AST visits by default. When skipped sources, unresolved imports or scope limits prevent a complete answer, the result SHALL mark partial coverage, retain verified findings that fit, identify the gap and provide a next step. Under ordinary response budgets it SHALL identify known skipped and unresolved import files with bounded relative paths. Results SHALL remain within existing safety and response limits.

#### Scenario: An oversized consumer becomes readable

- **GIVEN** a selected TypeScript function, a verified caller and a second caller one byte above the source cap
- **WHEN** an agent requests relationships and removes the extra byte in the same session
- **THEN** the first response reports partial coverage and the skipped file while preserving the verified caller, and the next response includes both live callers

#### Scenario: No supported callers

- **WHEN** a supported target has no callers and all eligible sources were analyzed without unresolved imports
- **THEN** the result distinguishes an empty supported search from an incomplete search

#### Scenario: A valid request reaches the scope limit

- **WHEN** discovery reaches the file or total source bound
- **THEN** the tool returns a machine-readable partial answer with a relevant reason and a next step
