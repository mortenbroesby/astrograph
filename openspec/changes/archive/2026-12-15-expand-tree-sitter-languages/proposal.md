## Why

A developer tracing a service from a TypeScript client into Zig or Rust cannot yet select and reopen those backend declarations. Astrograph already has a reusable Tree-sitter query engine. The next constraint is getting a grammar, its rules and its verified operations into a local build together.

## What changes

- [Plan the epic](../../../../specs/implementation/tree-sitter-language-expansion.md) around one mixed-checkout journey. Extend [#458](../../../../engineering/backlog/458.md) after the [declaration migration](../../../specs/declaration-language-support/spec.md).
- Implement Zig first in the production engine. Use explicit dialect identity, a lazy grammar provider, a shared tree walker and checked symbols through the existing declaration operations. Begin with file-level named functions, direct const-bound struct, union and enum declarations and their direct named functions as methods.
- Implement Rust next through the same engine. Migrate remaining consumers and retire superseded routes while preserving existing JS/TS, Python and C# scopes. Qualify the settled architecture for installed use, regressions and cost.
- Go is parked until explicitly resumed.
- Keep later language promotions and relationship analysis separately reviewable. The first approved [contract](../../../../engineering/tasks.json), `ship-zig-declaration-runtime`, covers production Zig only.

## Capabilities

### New capabilities

None. Extend the existing registered declaration capability.

### Modified capabilities

- `declaration-language-support` — require offline readiness, consistent operation routing and current Zig and Rust declaration evidence.

## Impact

Future work touches grammar dependencies, declaration routing and projection, index preparation and identity, file and directory outlines, search, selected reads, installed packages and native checks. Additional matches can change ranking, counts, truncation and coverage in mixed repositories. The [design](design.md) defines boundaries and reversal conditions. The [tasks](tasks.md) track evidence and remain open until verified.
