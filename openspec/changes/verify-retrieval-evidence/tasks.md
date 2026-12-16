## Public controls

- [x] 1.1 Reproduce the [owner and passage gaps](design.md#context) on the installed baseline.
- [ ] 1.2 R2. Exercise stale refusal, the same-body owner swap and distinct copies in both discovery modes.
- [ ] 1.3 R7. Exercise clipped and shifted evidence and a following unrelated block with original fixtures.
- [ ] 1.4 Challenge both checks independently and verify the submitted commit through hosted CI.

## Merged replay

- [ ] 2.1 The #174 retrieval owner installs the clean integrated squash using `cargo install --locked --offline --path . --root "$install"` into a fresh directory. Run `python3 -B rust/tests/worktrees.py "$install/bin/astrograph" RetrievalEvidenceTests -v`. Confirm Envelope at [112,162), both copied paths, and exact action recovery without credit for unrelated lines. Repeat the two pinned framework queries in [the baseline](design.md#context). Record commit, executable digest and outcomes separately for [R2](../../../engineering/backlog/174.md#retrieval-roadmap) and [R7](../../../engineering/backlog/174.md#search-roadmap). Leave R3 and R8 open.
