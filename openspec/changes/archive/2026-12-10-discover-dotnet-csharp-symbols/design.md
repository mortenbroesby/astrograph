## Context

Story 2.1 of the [Tree-sitter refactor](../2026-12-15-consolidate-tree-sitter-analysis/tasks.md) starts with the v2 catalog item list in [dotnet/eShop](https://github.com/dotnet/eShop/tree/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd). On installed Astrograph `ffebb754`, CLI and MCP could open labeled route, program, solution and project lines. Exact declaration search returned no matches and named-file lookup reported unsupported source. The [four-file oracle](baseline.json) records the source coordinates and file digests. Source stays local when running the replay. [Upstream MIT license](https://github.com/dotnet/eShop/blob/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd/LICENSE)

## Goals

- Locate the route registration and its named handler with precise ownership and coordinates.
- Keep the installed frontend journeys and exact source boundaries intact.
- Use the existing declaration records and cache. Keep one public workflow across CLI and MCP.

## Decisions

1. Use the published [Tree-sitter C# grammar 0.23.5](https://docs.rs/tree-sitter-c-sharp/0.23.5/tree_sitter_c_sharp/) with the current runtime. Verify ABI compatibility and successful parsing of the pinned Catalog API before widening production routing. Start with declarative class and direct class method captures.
2. Add a declaration-only C# grammar tag with a distinct cache identity in the existing dialect carrier. Keep JavaScript/TypeScript path routing, parser validation and relationship consumers on their existing dialects. Reuse the parser registration, coordinate projection and pending warmup record, with the C# tag introduced by declaration path selection. Preserve the existing grammar/query/lock cache namespace. Exercise the private C# constructor through declaration discovery, preparation and file outline. This lets the Python excerpt claim keep its existing ownership of `src/search.rs` while the first .NET story proceeds.
3. Keep solution and project inspection in the existing text read path for this story. Matching method names are syntactic evidence. Verified endpoint binding and project-aware relationship or impact analysis belong to Story 2.2.

## Grammar smoke check

An isolated, locked Rust probe loaded the published C# grammar into Tree-sitter 0.27.2 and parsed the pinned Catalog API without syntax errors. A minimal class-method query found both methods under `CatalogApi`: `MapCatalogApi` starts at line 13, byte 344 (its method span ends at byte 5950), and `GetAllItems` starts with attributes at line 130, byte 6340 (its span ends at byte 7881). The separate handler signature oracle starts on line 131. Public routing and installed tests are still open. `MapCatalogApi` spans 5,606 bytes and exceeds the existing 4,096-byte hard excerpt limit. Full source read at lines 13–120 already rejects in both adapters and offers lines 13–88. Preserve the limit and declaration omission behavior. Outline the registration precisely and reopen the route at line 27 in a bounded read. The `GetAllItems` body fits the existing excerpt limit.

## Risks and verification

- A same-name method in a second class or overload can mislead an agent. Include ownership, retain distinct matches and exercise ambiguity through both adapters.
- An edit can leave a stale prepared row or selection. Rename to a same-length name in one linked worktree and compare each side against a cold run.
- A recoverable grammar error can produce plausible spans. Use an original malformed control and require partial or unresolved coverage.
- Keep the smallest regression fixture original. Use the pinned eShop artifacts to confirm the workflow and avoid runtime or CI dependence on the external checkout.
