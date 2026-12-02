# Asking for exact supporting lines

All eight Codex sessions completed. Each chose Astrograph’s search as its first tool. Asking for exact supporting lines produced more source links in every matched pair. **No answer in either condition passed the frozen end-to-end citation score.** [Per-attempt observations](observations.json)

| Signal | Original question | Revised citation wording |
| --- | ---: | ---: |
| Completed sessions | 4/4 | 4/4 |
| Used the active implementation and explained it factually | 4/4 | 4/4 |
| Covered every material step in the blind review | 3/4 | 4/4 |
| Independent reviewer judged the citations sufficient | 0/4 | 2/4 |
| Passed every frozen source and citation check | 0/4 | 0/4 |

The two answers accepted by the blind reviewer were the edited Garden and edited Pond. The edited Pond answer cited the active initializer, the new 24-meal count and the early return when paused. The frozen timer check also required the effect declaration on line 18 and closing punctuation on line 23. The ownership check required the component declaration and the world-state binding on lines 9–10. All four lines were absent from the answers’ linked coordinates in this slot. The reviewer accepted the explanation. The mechanical check rejected it. Both judgments are preserved.

Some omissions changed what the reader could verify. For example, the revised original Garden answer explained how the engine worked and gave its behavior, but lacked a link establishing which engine the component imported. Adding more links did not establish that connection.

## Source delivery and tool choice

The first provider request in every slot matched its registered question, model, effort and directly offered Astrograph tool definitions. All eight chose `search_code` first. The ten Astrograph calls comprised eight successful searches, one failed search and one successful `follow_import`. The nine successful responses delivered 43 spans whose bytes matched the active checkout. These counts describe delivery. They do not measure unique contribution or savings.

In slot 6, after a successful five-span search, Codex issued a second search with an empty query. The server rejected it with the nonempty-query validation error. The frozen assessor expected JSON and recorded a delivery error for that slot. The supplemental replay matches each authenticated terminal tool response to the output in the subsequent provider request. It preserves the first five spans and records the failed call separately. The original delivery error and the failed wording gate remain in the observations.

## Verification and limits

The reviewer accepted the committed freeze, private roster digest and exact launcher before dispatch. The source scorer accepted complete single-line references in all four cases and rejected links that stopped at the first line. The independent reviewer received shuffled verbatim answers, the rubric, source copies and material labels with question text removed. The independent grading client made zero tool calls. The OS isolation check confirmed the scored roster, key, plans and repository were unreadable to it. [Freeze](freeze.json) · [Single-line controls](single-line-controls.json) · [Review and capture receipts](receipts.json)

This wording diagnosis demonstrates voluntary tool use in these eight sessions. Its small paired sample, previously evaluated controls and the missing complete source score leave the product qualification open. A fresh qualification should freeze the source that distinguishes a correct explanation from a plausible wrong one, then retain positive, missing-evidence and inactive-implementation controls. The matched shell comparison and savings measurement remain outstanding.

## Exact-head review corrections

The historical preregistration is unchanged. Its `roster_citation_controls`
identify negatives missing `ripple-trigger` or `reset-trigger`; they are not the
controls in the pinned `single-line-controls.json` artifact. The frozen artifact
instead removes supporting lines from `garden-ref` or `world-owner`. Its digest
is the freeze's `citation_controls_sha256`:
`3d271ddcd6015b4580e7cf1b879d50ece4812c311544980f20c41fe9a2acf064`.
[Reconciliation](review-corrections.json) preserves both identities, including
each positive/negative answer digest. Re-executing the frozen controls reproduced
the artifact byte for byte: four positives pass, four incomplete negatives fail.
This reconciles the public records; it does not retroactively change the
preregistration or establish that the two sets were identical before dispatch.

The supplemental `authenticated_wording` gate verifies all eight registered
questions and completed, grade-bound exact answers independently of delivery.
It reports `protocol_verified: true`, original grounded 0/4, revised grounded
0/4, and `citation_signal: false`. The historical `wording` summary still reports
`protocol_verified: false` because slot 6 failed late delivery decoding. That
historical result and every observation remain unchanged. The supplemental
per-call replay still records nine successful responses, 43 exact spans and one
failed search. No citation improvement or fresh qualification is claimed.

Replay now uses a content manifest whose digest is pinned in the entry point.
The manifest carries the same frozen scorer/dependency bytes previously checked
through intermediate commits; it also pins the historical preregistration and
citation controls. No frozen scorer, label, rubric, source manifest, grade or
historical observation was edited. This allows integrated squash checkouts to
replay without the intermediate commits. Private captures at their registered
paths, the pinned executable/catalog and clean decoder checkout remain required.

Validation on the working tree based on `70509bd2f90c1d5e75c2bdaa9ee15582019f85b9`:

- Before correction, the three new review regressions failed. The historical
  replay also exited 1 in an exported source tree with no `.git`, failing while
  looking up the intermediate freeze commit.
- `python3 -B -m unittest discover -s benchmarks/frontend-lab/trace-exact-lines-diagnostic -p 'test_*.py' -v`:
  14 tests passed, including question/answer tampering, altered source/manifest,
  symlinks, import shadows, poisoned bytecode and failed downstream delivery.
- The full `wording_replay.py` command in [README.md](README.md), using the retained
  inputs in ignored `target/replay-review/inputs.json`: exit 0. Removing its two
  supplemental fields reproduces `observations.json` exactly as parsed JSON.
- The same full command in `/tmp/wording-no-history-v0k4f3vw`, a `git archive HEAD`
  export overlaid with this diagnostic's changes and containing no `.git`: exit 0,
  with byte-identical full replay output. The output digest is retained in
  [review-corrections.json](review-corrections.json).
- `python3 -B benchmarks/frontend-lab/trace-exact-lines-diagnostic/single_line_controls.py /private/tmp/astro-citation-scored.pZJlgR/stages`:
  exit 0; `cmp` against the frozen `single-line-controls.json` also exited 0.
- Selected source-bytes check from `docs/rust-verification.md`:
  `python3 -X utf8 rust/tests/worktrees.py /private/tmp/astro-direct-integrated-binary.IfOYkO/astrograph -v -k test_byte_offsets_select_the_exact_excerpt`:
  one test passed. `cargo test --locked generated_bindings_recover_the_exact_live_bytes`
  could not run (exit 127: Cargo unavailable). No Rust source changed.

Friction: the stock preflight warned that sandbox restrictions prevented PATH
aliases, but both full replays succeeded. The private evidence and external
decoder remain prerequisites; this is an offline reproduction, not a new provider
trial. Commits, remote actions and independent review remain with the controller.
