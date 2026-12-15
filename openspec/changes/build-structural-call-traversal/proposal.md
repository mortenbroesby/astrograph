## Why

A developer checking whether a function can be safely changed can lose its only caller when an unrelated module acquires a type annotation. [#756](https://github.com/mortenbroesby/astrograph/pull/756) fixed the literal-data example from [#735](https://github.com/mortenbroesby/astrograph/issues/735#issuecomment-7715185717). On the merged build, both typed constants and ordinary exported utilities still reproduce the omission. An empty partial answer cannot establish absence.

## What Changes

- Build request-local structural facts from checked Tree-sitter syntax. Separate possible consumers from declaration providers.
- Expand incoming candidates from a selected symbol. Spend binding and resolution work on demand while preserving evidence for unresolved relationships.
- Share facts across impact, hierarchy and references in separately tested migrations.
- Qualify on generated pressure cases and authorized real checkout tasks. Compare with JCodeMunch at equivalent evidence quality.

## Capabilities

### New Capabilities

- `relationship-traversal` defines structural discovery, verification and reuse across relationship operations.

### Modified Capabilities

- `verified-call-impact` requires stable caller discovery under typed, function and disconnected call pressure.

## Impact

Start with the Rust JS/TS call-impact analyzer, its CLI and MCP tests, and an opt-in replay. Later stories touch hierarchy, references and benchmarks. Existing limits, partial coverage and the explicit impact-only unlimited visit option remain. No persistent index, new grammar, daemon or new dependency is required for the first story.
