## 1. Compatible workflow

- [x] 1.1 Replay the same depth-one caller request through public MCP on the pinned Express checkout. Check client-consumed response fields and exact live call sites.
- [x] 1.2 Return a supported result or a clear scope/error indication for invalid symbol, repository, direction and depth.

## 2. Source verification

- [x] 2.1 Verify named functions, direct calls, immutable aliases and local named imports. Exclude shadowed names and unrelated properties. Recheck after edits.
- [x] 2.2 Measure true, missed and spurious callers on independent JS/TS fixtures and the pinned comparator. Record response tokens, latency, limits and a counterexample before generalizing.

Evidence: [public replay, matched observations, commands and limitations](../../../benchmarks/jcodemunch-matched/direct-callers/README.md). Original measurement fixtures and labels are separate from implementation regression inputs; they remain self-authored and need controller-owned independent review.

Delivery remains blocked at the existing native stdio golden-schema gate: all 31 original observations and schemas match, but adding `get_call_hierarchy` changes the frozen complete tool list. The golden file is outside this contract's write roots and remains unchanged. The controller owns the additive schema update, review, commits and remote delivery. This checklist records exercised work, not a passing full integration gate.
