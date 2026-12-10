# Reuse the caller tree when following imports

A developer inspecting a TypeScript or JavaScript file should be able to follow a verified relationship without reparsing the source file for each destination. This is the first implementation story in the frontend milestone.

## Baseline

A single bounded source read on each retained Restart checkout called Tree-sitter three times on the component source and once on each of two destinations. Both responses returned the same number of verified connections, with the expected active hook in each checkout. The caller was parsed once for handler selection and then again for each import resolution. [Reproduced diagnosis](https://github.com/mortenbroesby/astrograph/pull/621)

## Acceptance

- [ ] Reuse the already validated caller tree from the same source bytes. Maintain the standalone import tool’s existing freshness and workspace eligibility checks.
- [ ] Verify original and edited Restart through CLI and MCP. Reduce the caller parse count from three to one per request. Preserve both verified relationships, their exact current source coordinates and the distinct active hook.
- [ ] Exercise an ordinary non-UI JS or TS import, a shadowed or same-name binding, and a retargeted linked checkout. Preserve ambiguity handling, unavailable source handling and response limits.
- [ ] Run independent exact-head review and CI, merge, then replay an installed build from main.
