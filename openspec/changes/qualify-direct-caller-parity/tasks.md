## 1. Direct caller feature

- [ ] 1.1 Find direct callers of the same selected function on pinned Express through each product’s public interface. Verify identities, exact live call sites and missing or incorrect callers.
- [ ] 1.2 Return a supported result or a clear scope/error indication for invalid symbol, repository, direction and depth.

## 2. Source verification

- [ ] 2.1 Verify named functions, direct calls, immutable aliases and local named imports. Exclude shadowed names and unrelated properties. Recheck after edits.
- [ ] 2.2 Measure true, missed and spurious callers on independent JS/TS fixtures and the pinned comparator. Record response tokens, latency, limits and a counterexample before generalizing.
