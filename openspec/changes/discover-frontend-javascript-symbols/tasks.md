## 1. Discover and open registered JavaScript declarations

- [x] Observe the outline-versus-search gap in the shared original and edited fixture.
- [x] Record the original and edited observed snapshots, labelled byte and line ranges, same-name decoy, and TypeScript control in [baseline.json](baseline.json).
- [x] Extend the regression fixture with a path move and a call-only decoy.
- [x] Reuse registered dialect selection for direct lookup, exact, ranked and selected discovery, and prepared indexing.
- [x] Verify case-sensitive exact and stable ranked output, range handoff, MCP stale selections, malformed or unavailable coverage and bounded responses.
- [x] Verify cold, prepared, unchanged and post-edit results, recording parse and reuse counts and checking TypeScript and Python controls. Exercise byte-identical JavaScript and TypeScript under opposite preparation orders to prove the cache keeps grammar-specific records.
- [x] Pass independent exact-head checks, merge and replay an installed build from main.


## Installed verification

[PR #630](https://github.com/mortenbroesby/astrograph/pull/630) merged as
`9757b4190a0c59ada1639ca47daee67b2c014ebf`. The installed replay followed exact and ranked JavaScript
results into exact current ranges through CLI and MCP. A linked file move
invalidated the old MCP selection and preserved the original checkout.
The cold and first edited lookups each parsed one file. The prepared and
unchanged edited lookups each reused one record. Byte-identical invalid
JavaScript stayed partial while valid TypeScript reused its own record in
both preparation orders. TypeScript, Python, the same-name declaration and
call-only decoy remained covered by the focused and broader checks.
