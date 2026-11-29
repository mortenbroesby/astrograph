## 1. Delivery and acceptance

- [x] 1.1 Freeze a second independently labeled behavior and its negative control before tuning. Verify the pinned exports against Git blobs.
- [x] 1.2 Reproduce Canvas TV and Orbit over stdio. Save per-hop observations and exact returned spans for both misses and the successful controls.
- [x] 1.3 Repeat the replay and compare verdicts. Name the smallest supported correction, its failing fixture and any unresolved cause.

The scoped occurrence comparison and its path-selection policy are recorded in [the Frontend Lab replay](../../../../benchmarks/frontend-lab/README.md#scoped-occurrence-replay). This is scripted evidence, not an unprompted client trial.

The independent oracle landed in PR #228 before tuning. The file-scoped controls identified passage selection as the first observed loss; the new replay recovered both missing spans and produced identical reports twice. Broader ranking and unprompted adoption remain open.
