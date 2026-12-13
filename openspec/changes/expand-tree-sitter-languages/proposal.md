## Why

A developer tracing a service from a TypeScript client into Go or Rust can search text today, but cannot select and reopen those backend declarations. Astrograph already has a reusable Tree-sitter query engine and a test-only Go registration. The next constraint is getting a grammar, its rules and its verified operations into a local build together.

## What changes

- [Plan the epic](../../../specs/implementation/tree-sitter-language-expansion.md) around one mixed-checkout journey. Extend [#458](../../../engineering/backlog/458.md) after the [declaration migration](../../specs/declaration-language-support/spec.md).
- Rebuild declaration handling around a typed language catalogue, lazy grammar provider, shared tree walker, specialised extraction and checked symbols. Migrate existing consumers and retire the old paths. Compare individually pinned grammars with a curated bundled provider under the same offline and distribution constraints.
- Qualify Go first, then Rust. Preserve existing JS/TS, Python and C# scopes. Make ownership, unsupported syntax and stale reads observable.
- Keep later language promotions and relationship analysis separately reviewable. This proposal changes no runtime, dependency, release, queue approval or public schema.

## Capabilities

### New capabilities

None. Extend the existing registered declaration capability.

### Modified capabilities

- `declaration-language-support` — require offline readiness, consistent operation routing and current Go and Rust declaration evidence.

## Impact

Future work touches grammar dependencies, declaration routing and projection, index preparation and identity, file and directory outlines, search, selected reads, installed packages and native checks. Additional matches can change ranking, counts, truncation and coverage in mixed repositories. The [design](design.md) defines boundaries and reversal conditions. The [tasks](tasks.md) track evidence and remain open until verified.
