## 1. Deliver repeated source evidence

- [x] 1.1 Reproduce the [baseline](design.md) and add a distinct package layout with a nested identical decoy, multibyte text, CRLF and competing bindings.
- [x] 1.2 Share verified span selection across both lookup loops. Preserve full first proofs and existing freshness and budget checks. Document repeated excerpts.

## 2. Verify delivery

- [x] 2.1 Exercise both public adapters on the candidate, including retargeted and untouched checkouts, stale lookup, single use, ambiguous location and tight budgets. Compare every byte and line to independent expectations. Reject a disposable coordinate-shifted binary.
- [x] 2.2 Verify exact-head hosted tests and independent read-only positive and negative replays. After integration repeat the baseline and record coverage separately from agent outcomes.

[PR #707](https://github.com/mortenbroesby/astrograph/pull/707) merged at `ff346cfc`. On the [baseline](design.md), both adapters recovered all 45 calls from a previous size error. At 16,384 bytes the CLI returned 18 uses and MCP returned 15, up from two each. Both reported omissions. The stale target retained only the direct consumer. The merged replay also rejected a string posing as an export and kept separate first proofs for two names in one import.

[Candidate CI](https://github.com/mortenbroesby/astrograph/actions/runs/49158182950) passed all 549 checks and the Rust job. A local disposable build reported byte 6,123 instead of 6,122. Both the adapter test and independent replay rejected it. Large maps can still exhaust the budget. This measures source delivery. The [agent repair](../../compare-workspace-agent-repairs/tasks.md) remains unobserved.
