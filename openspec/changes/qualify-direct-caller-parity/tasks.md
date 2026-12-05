## 1. Compatible workflow

- [ ] 1.1 Replay the same depth-one caller request through public MCP on the pinned Express checkout. Check client-consumed response fields and exact live call sites.
- [ ] 1.2 Return a supported result or a clear scope/error indication for invalid symbol, repository, direction and depth.

## 2. Source verification

- [ ] 2.1 Verify named functions, direct calls, immutable aliases and local named imports. Exclude shadowed names and unrelated properties. Recheck after edits.
- [ ] 2.2 Measure true, missed and spurious callers on independent JS/TS fixtures and the pinned comparator. Record response tokens, latency, limits and a counterexample before generalizing.
