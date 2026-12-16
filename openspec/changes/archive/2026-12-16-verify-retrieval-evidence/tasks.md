## Public controls

- [x] 1.1 Reproduce the [owner and passage gaps](design.md#context) on the installed baseline.
- [x] 1.2 R2. Exercise stale refusal, the same-body owner swap and distinct copies in both discovery modes.
- [x] 1.3 R7. Exercise clipped and shifted evidence and a following unrelated block with original fixtures.
- [x] 1.4 Challenge both checks independently and verify the submitted commit through hosted CI.

## Merged replay

- [x] 2.1 The #174 retrieval owner installs the clean integrated squash using `cargo install --locked --offline --path . --root "$install"` into a fresh directory. Run `python3 -B rust/tests/worktrees.py "$install/bin/astrograph" RetrievalEvidenceTests -v`. Confirm Envelope at [112,162), both copied paths, and exact action recovery without credit for unrelated lines. Repeat the two pinned framework queries in [the baseline](design.md#context). Record commit, executable digest and outcomes separately for [R2](../../../../engineering/backlog/174.md#retrieval-roadmap) and [R7](../../../../engineering/backlog/174.md#search-roadmap). Leave R3 and R8 open.

### Installed results

[PR #813](https://github.com/mortenbroesby/astrograph/pull/813) merged
`d16a7100ffda0a4d3e442b53441f868deff03738` with an identical tree at
`4fcd6d6d56d38138d7269a686f7189ab2e607366`. Independent verification
accepted both criteria. [Hosted CI](https://github.com/mortenbroesby/astrograph/actions/runs/49736140138)
passed the two named tests and the Linux gate with zero skips. The local
gate returned nonzero for one macOS byte-filename skip in caller tests.
The offline installation on Intel macOS with Rust 1.90.0 produced SHA-256
`1955b7c455b93a7e7b60b52228f65af5c20bd7aa307d17cb7095f589930ba495`.
Both [public tests](../../../../rust/tests/retrieval_evidence.py) passed.

**R2**. The first read verified Envelope at [37,87). After the swap the
saved handle returned stale without an excerpt. Both modes recovered only
Envelope at [112,162), lines 8–10. Search, outline and selected read took
three calls after stale. Direct declarations and outline took two. The
copy case retained Copy.ts and Parcel.ts. Substituting the wrong owner,
dropping a copy or opening the other path failed the control.

**R7**. In both original fixtures the first search returned lines 1–12.
Reading 13–18 recovered the statement. A one-line shift returned 13–19
directly. The tests rejected a missing action, shifted byte offset, false
line label, wrong requested range and stale response. The exact action
alone and as an additional search hit both earned credit.

On both the baseline and merged installations, none of the first five
results in either pinned framework contained an accepted action. Reading
the next six lines in rank order recovered Express line 483 on read four
and Gin line 313 on read one. No framework source was added. R3 and R8
remain separate trials for reducing those recovery costs.
