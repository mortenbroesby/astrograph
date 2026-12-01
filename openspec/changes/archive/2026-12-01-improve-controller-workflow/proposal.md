## Why

Astrograph's controller protects candidate identity and shared ownership. Recent sessions also show that a correctly stopped experiment can be rejected as incomplete, and that setup failures and opaque blockers can require repeated worker launches or manual reconciliation.

## What Changes

| Priority | Change | Why it matters |
| --- | --- | --- |
| P1 | Make a verified qualification stop an explicit integration outcome. Gate the measured comparison separately. | #372 surfaced a contradiction in the approved protocol: six answers used supporting source, zero passed the frozen range rule, and the rule required stopping before measurement. The verifier still expected comparison evidence. This directly blocks delivery of a current product diagnostic. [Trial](https://github.com/mortenbroesby/astrograph/pull/372) |
| P2 | Check declared role prerequisites in the worker's actual sandbox before charging an attempt. | The compact-search reviewer could not replay a pinned decoder. In #254, the offline verifier got a hosted URL while prepared evidence was already local. Current receipt support covers several inputs but leaves preparation and accessibility checks to the operator. [Compact search](https://github.com/mortenbroesby/astrograph/pull/227) · [Evidence friction](../../../../.friction/active/2026-11-29-verifier-local-evidence-inventory.md) |
| P2 | Pin the documents that define acceptance and use consistent, path-aware write scopes. | An unrelated backlog edit blocked the refreshed #307 parity submission. The current matcher also incorrectly treats sibling file names with a common prefix as overlapping. A small correction improves parallel delivery and prevents file scopes from matching unintended paths. [Rebase friction](../../../../.friction/active/2026-11-29-rebased-claim-submit.md) |
| P2 | Make eligibility and resumption explainable with a read-only controller command. | The selector currently returns the same error for multiple causes. A stopped operator must reconstruct claim, candidate, review, and remote PR state to find the next valid action. [Selection](https://github.com/mortenbroesby/astrograph/blob/7b6f3cc54b8bfc96eaa5ceb87c42c96cee737ed7/engineering/runner.py#L46-L56) · [Recovery](https://github.com/mortenbroesby/astrograph/blob/7b6f3cc54b8bfc96eaa5ceb87c42c96cee737ed7/engineering/controller.md) |

The audit screened 84 prior Codex sessions and 11 Copilot trial sessions available locally from November 28 through December 1, plus the shared ledger. Of 74 verifier attempts, 35 were rejected. Of those, 28 recorded at least one unverified criterion and nine recorded at least one failed criterion, with some overlap. These are counts of recorded review outcomes. The share of avoidable retries is unknown.

Retain the safeguards that have demonstrated value. Exact-candidate review held #338 despite green CI when original provenance and reader blinding were unverified. Shared claims allowed #360 and #356 to proceed concurrently. [Original calibration](https://github.com/mortenbroesby/astrograph/pull/338) · [Witnessed calibration](https://github.com/mortenbroesby/astrograph/pull/363) · [Traversal diagnostic](https://github.com/mortenbroesby/astrograph/pull/360) · [SDK migration](https://github.com/mortenbroesby/astrograph/pull/356)

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `engineering-coordination` covers approved conditional outcomes, launch readiness, exact write scopes and read-only recovery guidance.

## Impact

The controller, task contracts, controller tests, and operating guide are the expected touchpoints. Use the existing linked-worktree registry, verifier and GitHub receipts. Rehearse behavior with disposable claims and pinned evidence. Live claims retain their approved inputs and owning sessions.
