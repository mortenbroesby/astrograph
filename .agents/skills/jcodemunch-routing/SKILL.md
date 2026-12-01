---
name: jcodemunch-routing
description: Use indexed search for unfamiliar code, callers, and change impact.
---

Use [Semble](../../instructions/semble-search.md) for behavior with no known file or symbol. Verify a hit, then use it for JCodeMunch references. For unfamiliar multi-file work, start with a focused index query. Read known lines or unindexed files directly.

- Resolve the absolute checkout with `resolve_repo`. Verify root, freshness and relevant uncommitted changes. Reuse the repo ID while those stay valid.
- For a missing or stale index, use path-keyed `index_folder` with `use_ai_summaries: false`, then resolve again. Refresh edited files surgically when possible. Check full relevant coverage for broad caller questions.
- Use `search_symbols` for definitions, `get_file_outline` and `get_symbol_source` for implementation, `find_references` for callers, and impact analysis for changes. Use `get_ranked_context` when you only have a feature or identifier. Set small budgets and verify consequential edges in source or tests.
- Discover deferred tools by name. If the strict shell hook blocks native search, follow its route. Directory coverage alone does not establish freshness. For an unavailable tool or coverage gap, use targeted native search and record the limitation.
- In Codex, trust the project hook in `/hooks` and reload. Install the CLI on the hook PATH with `uv tool install jcodemunch-mcp==1.108.501`. A missing executable or timeout permits native search. Operators can set `JCODEMUNCH_ENFORCE=advisory` or `off`.
- For consequential decisions, record the question, checkout, result and coverage gap. Measure before claiming token savings.
