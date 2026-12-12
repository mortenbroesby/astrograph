## Why

A developer inspecting an interface in a prepared C# project needs to
find the classes that actually implement it and open the exact current
declarations. Existing Astrograph compiler evidence resolves method
references. It has no interface implementation operation.

The sealed Catalog.API preparation includes the relationship from
CatalogAI to ICatalogAI and exact definition spans for both. In the
same tracked source, jCodeMunch 1.108.501 found CatalogAI as its
implementation candidate. [Pinned labels and observations](baseline.json)

## What changes

- Add CLI and MCP lookup for verified class implementations of a selected
  C# interface in one explicitly prepared project.
- Return exact current source coordinates for the interface, each verified
  implementation and the base-list reference establishing directness.
- Reject stale, ambiguous, unsupported and wrong-checkout evidence with
  explicit outcomes. Preserve current reference and source retrieval.

## Capabilities

### New capabilities

- `prepared-csharp-implementations` verifies direct class implementations
  of an interface from prepared compiler evidence.

## Impact

The operation uses the existing Rust SCIP reader, Tree-sitter C# syntax
and preparation trust boundaries. It executes no compiler or build.
Inherited and external implementations, method implementations and a
general hierarchy operation remain outside this increment.
