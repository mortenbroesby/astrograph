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
