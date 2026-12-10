## 1. Remove duplicate Python parsing

- [x] Trace both parse sites on a ranked Python implementation request and confirm they consume the same verified source bytes.
- [ ] Reproduce the parse count on a request that reaches both excerpt decisions. Share one syntax tree within that request.
- [ ] Verify equivalent CLI and MCP excerpts on original, edited, malformed and byte-bounded inputs.
- [ ] Independently review and merge the first refactor.

## 2. Consolidate syntax consumption

- [ ] Trace parse and tree-walk counts through declaration, outline, import and call navigation on Python and JS/TS.
- [ ] Eliminate the next proven repeated read, parse or walk while retaining exact current evidence.
- [ ] Check unchanged-snapshot reuse and independent linked worktrees after edits.

## 3. Simplify retrieval boundaries

- [ ] Exercise general range, symbol and relationship retrieval on JSX, Python and a non-UI cross-file example.
- [ ] Decide where verified enrichment belongs, including the held JSX extension.
- [ ] Remove a redundant or overly narrow path after its replacement passes the same developer journey.

## 4. Verify the refactor

- [ ] Record parse counts and correctness for cold, warm and edited cases.
- [ ] Compare elapsed time for equivalent requests after the structural improvements land.
