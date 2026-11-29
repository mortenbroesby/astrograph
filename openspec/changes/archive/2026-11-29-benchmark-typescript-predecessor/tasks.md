## 1. Pinned TypeScript predecessor

- [x] 1.1 Freeze the roster, provenance and bounded query and expansion policy before evaluating useShallow.
- [x] 1.2 Capture both attempts including failures, index state, source evidence and unknown costs.
- [x] 1.3 Reuse the frozen source grader and verify deterministic replay, wrong-source and missing-row controls.
- [x] 1.4 Independently repeat one real expansion and record the evidence and limitations.

An independent reviewer repeated the useShallow expansion at rank 1, verified bytes 75–353 against the pinned Git blob, rehashed a wrong source and rejected it, and rejected a missing trial and reordered commands. Earlier failure handling lost measured prefixes and a nested export selected the enclosing Git worktree. Regression cases retain those observations.

Independent review and exact-head CI are recorded in [merged PR #285](https://github.com/mortenbroesby/astrograph/pull/285).
