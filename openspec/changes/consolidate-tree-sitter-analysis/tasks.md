## 1. Frontend milestone

### Story 1.1 — Follow an import without reparsing the caller

- [x] Reproduce three caller parses for two verified connections on original and edited Restart.
- [x] Share the validated caller tree within import resolution. [Implementation and acceptance](stories/frontend-caller-tree.md)
- [x] Verify and merge the CLI and MCP replays, including a non-UI import and a shadowed binding.

### Story 1.2 — Search and open frontend text

- [x] Reproduce the current mismatch where lexical search can select an unlisted text file with an explicit include, while a range read rejects its extension. [Scoped text story](../open-scoped-frontend-text/tasks.md)
- [x] Give a bounded supported path from search result to exact current source for a frontend configuration or documentation file such as JSON or Markdown. Specify default and explicit scope behavior.
- [x] Verify edited bytes, UTF-8/CRLF coordinates, response bounds, ignored paths, non-text inputs and linked-checkout isolation. Confirm the plain-text path requires zero Tree-sitter parses. Merge and replay.

[Merged implementation and installed replay](../open-scoped-frontend-text/tasks.md)

### Story 1.3 — Carry JS and TS search or outline selections to exact source

[JavaScript discovery acceptance](../discover-frontend-javascript-symbols/tasks.md)

- [x] Pin the same discovery and source-opening task in a TypeScript module and a JavaScript module. Check JS exact and ranked symbol lookup against the existing outline coverage.
- [x] Carry each result unchanged into the exact source read in CLI and MCP. After a rename or move, confirm that a stale selection is rejected and a fresh selection opens the new source.
- [x] Close the demonstrated JS discovery or source-handoff gap. Merge and record the installed replay.

### Story 1.4 — Continue into verified relationships

[Budget-first source range acceptance](../bound-source-before-relationships/tasks.md)

- [x] Follow the selected source to a verified destination in both a UI and a non-UI workflow. Keep ordinary source reads useful on their own.
- [x] Test moved imports, ambiguous bindings and unavailable evidence under the same response cap.
- [x] Decide whether the shared result covers the user need behind #618. Preserve or retire that draft with an evidence link.
- [x] Merge the shared retrieval change and record the installed replay. Update the existing jCodeMunch feature inventory with supported workflows and explicit coverage gaps. Close the frontend milestone when all four stories have merged evidence.

## 2. .NET milestone

### Story 2.1 — Discover and open code in a representative .NET solution

- [x] Pin a representative C# solution and a real developer question. [eShop revision, file digests and evidence coordinates](../archive/2026-12-10-discover-dotnet-csharp-symbols/baseline.json)
- [x] Verify discovery, symbol or file selection, exact source opening and edit freshness through CLI and MCP.
- [x] Implement and merge [C# declaration discovery](../archive/2026-12-10-discover-dotnet-csharp-symbols/tasks.md) with regression evidence.

### Story 2.2 — Investigate a change across files

- [x] Establish an independent compiler baseline and a same-source jCodeMunch reference. [eShop Catalog route binding](stories/dotnet-project-binding.md)

- [x] Verify one practically useful relationship or impact path across the chosen solution. Distinguish verified and unresolved destinations. [Prepared C# references](../archive/2026-12-11-serve-prepared-csharp-references/tasks.md)
- [x] Exercise an edit, unrelated same-name declaration and linked-checkout isolation. Preserve the frontend regressions.
- [x] Merge and replay the installed solution workflow before closing the .NET milestone.

## 3. Compare Tree-sitter design and qualify improvements

- [x] Pin upstream architecture documentation and map the two retrieval paths.
- [x] Observe the initial JavaScript symbol and text handoff gaps on a shared original fixture.
- [ ] Compare the same cold, unchanged and edited workflows under equivalent response budgets. Record the observed bytes and locations and each tool's refresh operation.
- [x] Record local operation counts and independently verify the three shipped refactor changes.
- [ ] Record decisions and revisit conditions for the remaining comparison candidates in the existing parity inventory.
- [ ] Confirm the [epic exit criteria](comparison.md#evidence-required-to-finish-the-epic) after the frontend and .NET replays.

## 4. Optional follow-up

- [x] Reuse one verified Python tree for both excerpt decisions. Verify the operation count and exact CLI and MCP evidence, then merge and replay the installed change.

### Installed Python replay

[PR #644](https://github.com/mortenbroesby/astrograph/pull/644) merged at
`0a54c51e8446271525de95380ffe794deeed9b2d`. [Exact candidate CI](https://github.com/mortenbroesby/astrograph/actions/runs/48686196259)
and independent verification `cde62d06f74e` passed.

The original conditional fixture runs two Tree-sitter parse calls on
`b04e46dbe7f4096663702a9873cccfeb6787a050` and one on the locked install
from the merge. A debugger counted the same `ts_parser_parse` entry point
in both binaries with caching disabled. The explicitly scoped search and
the `discard(` exact-expression control retained zero parse calls.

The original, equals-sign, exact-expression and malformed controls returned
byte-identical pre-change and post-change results for each public adapter.
The original returned 288 CLI JSON bytes and
623 MCP result bytes at a 4,000-byte cap.
Each excerpt matched the current file bytes and line coordinates. The
installed worktree replay also checked a UTF-8/CRLF edit, persistent and
disabled caching, the untouched sibling, ranked terms and the uncertain
template. The caller and budget-first stories above retain the corresponding
Restart and ordinary non-UI checks.

To repeat the Python source check, run
`python3 -B rust/tests/worktrees.py BINARY -v -k test_bounded_python_condition_agrees_across_cli_mcp_cache_and_edits`.
The labelled fixture comes from the existing conditional-evidence OpenSpec.
The focused `python_excerpt_decisions_parse_one_verified_snapshot` Rust
test checks the operation count without a debugger.

## Prepared lookup replay

- [ ] Astra will replay the installed merge of `qualify-prepared-declaration-lookup` against the [paired workflow](comparison.md#prepared-lookup). Require the recorded reuse decision, exact owner and bytes, unresolved malformed input, rejection of stale source and unchanged sibling evidence. Link the verification and measured costs here before closing #746.

## Filtered coverage replay

- [ ] Astra will replay the installed merge of `preserve-partial-filtered-search` on a filtered oversized method, malformed source, live repair and genuine miss. Require honest coverage in both MCP response forms and preserve the bounded complete-miss retry. Recheck the [Catalog method](stories/dotnet-project-binding.md) when its excerpt does not fit.
