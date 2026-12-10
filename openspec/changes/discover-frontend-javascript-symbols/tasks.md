## 1. Discover and open registered JavaScript declarations

- [x] Observe the outline-versus-search gap in the shared original and edited fixture.
- [x] Record the original and edited observed snapshots, labelled byte and line ranges, same-name decoy, and TypeScript control in [baseline.json](baseline.json).
- [ ] Extend the regression fixture with a path move and a call-only decoy.
- [ ] Reuse registered dialect selection for direct lookup, exact, ranked and selected discovery, and prepared indexing.
- [ ] Verify case-sensitive exact and stable ranked output, range handoff, MCP stale selections, malformed or unavailable coverage and bounded responses.
- [ ] Verify cold, prepared, unchanged and post-edit results, recording parse and reuse counts and checking TypeScript and Python controls. Exercise byte-identical JavaScript and TypeScript under opposite preparation orders to prove the cache keeps grammar-specific records.
- [ ] Pass independent exact-head checks, merge and replay an installed build from main.
