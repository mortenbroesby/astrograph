## 1. Read the assertions for an explicitly matched test

- [x] 1.1 Reproduce the pinned assertion miss and independently label a separate nearby-test counterexample.
- [x] 1.2 Select bounded exact assertion evidence from the matched callback through the shared CLI and MCP path. [Merged implementation](https://github.com/mortenbroesby/astrograph/pull/573)
- [x] 1.3 Verify all seven pinned labels, original path order and response bounds, exact coordinates, unsupported and wrong-owner fallback, and a linked UTF-8/CRLF edit. [Exact product evidence](https://github.com/mortenbroesby/astrograph/pull/573)
- [x] 1.4 Pass [exact-head CI](https://github.com/mortenbroesby/astrograph/actions/runs/47751677205) and independent review. The merged build at `36653dc2` repeated both adapter replays and the linked-worktree test. [Post-merge proof](https://github.com/mortenbroesby/astrograph/pull/573)
