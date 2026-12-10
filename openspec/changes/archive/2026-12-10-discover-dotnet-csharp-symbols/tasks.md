## 1. Discover exact C# source

- [x] Pin the eShop question, four source files and exact evidence coordinates. Record the installed baseline gap in both CLI and MCP. [Baseline](baseline.json)
- [x] Verify the official pinned grammar against the current Tree-sitter runtime and Catalog API source. Register class and class method queries and reuse shared exact declaration, cache and file outline projections.
- [x] Add an original regression for valid/invalid syntax, class ownership, same-name methods, exact bytes and bounded responses. Keep existing JS, TS and Python behavior covered by their current regressions.
- [x] Replay the installed CLI and MCP on eShop. Discover and reopen the handler. For the oversized registration, verify truthful excerpt omission, exact outline coordinates and a bounded route read. Reopen the labeled program, solution and project lines. Confirm an equal-length rename in one prepared linked checkout agrees with a cold run and leaves the other checkout current.
- [x] Review the exact product candidate independently, merge and record the installed result in the parent epic.

The premerge verifier checks the installed candidate. After integration, the owning session replays an install of the merged revision and records its SHA and results before checking the last task off.

[PR #636](https://github.com/mortenbroesby/astrograph/pull/636) merged at `665d9039ed12cddaaf03abc2eb554178b7054154`. The [exact hosted checks](https://github.com/mortenbroesby/astrograph/actions/runs/48659179984) and independent review receipt `5571c0d8` passed before integration. A locked install from the merged revision passed the original and edited source replays plus the frozen native stdio checks.

## Installed eShop replay

The workflow uses four source and project files at [dotnet/eShop f75cb1d7](https://github.com/dotnet/eShop/tree/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd). The independently pinned labels are in [the baseline](baseline.json).

- The two adapters locate `CatalogApi.GetAllItems` at lines 130–167 and return the same 1,541 original bytes at 6340–7881. They report the owning class, reject the wrong case and omit an excerpt that exceeds its response limit while preserving the match count.
- The larger `MapCatalogApi` registration remains available by precise outline. The existing limit declines the full read and gives a bounded retry. The route at line 27 and the labeled program, solution and project lines reopen at exact coordinates.
- In the edited linked checkout, the renamed `GetNewItems` matched the scan-only and prepared responses. The original checkout retained `GetAllItems`. Scoped C# syntax failures remain incomplete and C# stays out of JavaScript relationship and lexical syntax paths.
- On the same four input files, jCodeMunch 1.108.501 retrieved the same handler bytes and reopened the labeled C# and project lines. Its tested configuration indexed three files and did not open `eShop.slnx`. A symbol query observed the rename before an explicit single-file refresh, and the original checkout retained its method. This comparison covers source and refresh behavior for the selected workflow. Latency and agent costs remain outside this check's scope.

Verified routing and cross-file change impact remain in Story 2.2.
