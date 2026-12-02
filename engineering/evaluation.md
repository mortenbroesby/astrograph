# Harness evaluation at bootstrap

The unit of product evaluation is a question answered with source evidence. The unit of harness evaluation is an approved task carried from contract through implementation, revision and independently verified delivery. A draft PR records progress toward delivery.

## Deterministic negative controls

On the same Python runtime, a four-case paired trial compared unittest's wasSuccessful() with the strict suite gate. Both accepted a passing case and rejected an assertion failure. The native verdict also accepted an empty suite and an all-skipped suite. The strict gate rejected both. This establishes a difference in check semantics. The trial does not measure model performance.

The POSIX runner suite exercises duplicate claims, isolated worktrees, pinned scopes, interrupted attempts, rejected review receipts, exact PR and CI identity, retry exhaustion and owner archival. Each fixture uses a temporary Git repository. Fixture clients supply controlled outcomes. Live client evidence is recorded separately.

## Live task and review

The first task used the contract at a500533. A native worker extended existing work with source-fingerprint validation before scoring any answers and a regression test. The first exact candidate cad6890 passed direct product tests and got a favorable read-only model review. Hosted CI rejected it because the gate's entry point could not resolve the test module. The independent source review also found that the recorder discarded parsed responses on citation failure. The controller persisted both causes as feedback for its bounded correction. This is direct evidence that an affirmative model verdict alone was insufficient.

Use the current #168 and #169 PR heads, exact-SHA CI links and issue #167 handoff for the latest result. Report tool counts, tokens, cost and human interventions as unknown unless the trace supports them. Owner approval remains pending. Repeat on the next accepted contract with the same disposition categories before claiming a change in throughput or reliability.

## Repeated delivery on the frontend trace contracts

Three of nine merged frontend-trace contracts used one implementer launch and one verifier launch. The other six used additional launches. Two deliveries required owner-authorized recovery. This gives the coordinator a baseline for worker launches and identifies where to inspect retries. The cohort covers merged deliveries only, so it cannot estimate the probability that a newly approved contract will finish unattended.

The cohort comprises all nine retained top-level `frontend-trace-*.json` submission receipts in the shared controller ledger on 2 December 2026, through PR #410. Each row links the merged PR and the successful CI run for its final candidate. Implementer and verifier counts include earlier candidates and all archived predecessor claims. A rejection counts a verifier attempt recorded as `review-rejected`. A reissue counts one recorded claim recovery. Multiple launches can reflect a changed candidate even when the previous worker exited successfully.

| Merged PR | Candidate | CI | Implementer launches | Verifier launches | Rejections | Reissues |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| [#389](https://github.com/mortenbroesby/astrograph/pull/389) | `1de74683` | [Run](https://github.com/mortenbroesby/astrograph/actions/runs/46662384561) | 3 | 2 | 0 | 0 |
| [#391](https://github.com/mortenbroesby/astrograph/pull/391) | `c9207801` | [Run](https://github.com/mortenbroesby/astrograph/actions/runs/46672555805) | 2 | 1 | 0 | 0 |
| [#393](https://github.com/mortenbroesby/astrograph/pull/393) | `6c4200c1` | [Run](https://github.com/mortenbroesby/astrograph/actions/runs/46680097496) | 1 | 1 | 0 | 0 |
| [#395](https://github.com/mortenbroesby/astrograph/pull/395) | `579b083f` | [Run](https://github.com/mortenbroesby/astrograph/actions/runs/46720045043) | 3 | 5 | 0 | 2 |
| [#397](https://github.com/mortenbroesby/astrograph/pull/397) | `af9d924b` | [Run](https://github.com/mortenbroesby/astrograph/actions/runs/46728223585) | 1 | 1 | 0 | 0 |
| [#399](https://github.com/mortenbroesby/astrograph/pull/399) | `c152c084` | [Run](https://github.com/mortenbroesby/astrograph/actions/runs/46757036589) | 2 | 2 | 0 | 0 |
| [#401](https://github.com/mortenbroesby/astrograph/pull/401) | `79868ea3` | [Run](https://github.com/mortenbroesby/astrograph/actions/runs/46745956247) | 1 | 1 | 0 | 0 |
| [#406](https://github.com/mortenbroesby/astrograph/pull/406) | `a257e49e` | [Run](https://github.com/mortenbroesby/astrograph/actions/runs/46822194994) | 3 | 4 | 1 | 1 |
| [#410](https://github.com/mortenbroesby/astrograph/pull/410) | `e7c69550` | [Run](https://github.com/mortenbroesby/astrograph/actions/runs/46832471471) | 3 | 3 | 1 | 0 |

To reproduce the counts with the retained ledger, start at each submission's `attempts`. Follow `reissued_from` to the archived claim with that identifier until the original claim. Check the task identifier at each hop and count each claim once. For the final verifier, compare its report bytes against `review_sha256` and its revision against the submission candidate, GitHub PR head and CI head. Check the PR merged and the run succeeded. GitHub provides public checks on the final delivery. To replay the intermediate counts on a fresh checkout, run `python3 engineering/evidence/replay_deliveries.py`. The [sanitized receipt extracts](evidence/frontend-trace-deliveries.json) preserve claim ancestry, attempt roles, revisions and outcomes. They support recounting the recorded launches. Authenticating the extracts against the original controller records requires the retained ledger.

**Recovery changes the conclusion.** PR #395's final receipt has a single verifier launch. Its two predecessor claims account for three implementer and four more verifier launches. Across the cohort, the complete chains contain 19 implementer and 20 verifier launches. Two verifier attempts were rejected. These are engineering-worker launches, separate from the product benchmark sessions those workers ran.

**Decision.** Retain the current authorization boundary. Three reissues across two deliveries document recovery decisions. The records do not identify every human interaction, and a GitHub account name cannot establish who operated it. Total manual interventions, operator time and unattended completion rate remain unknown. For a future comparison, select consecutive eligible contracts before their outcomes are known, include stopped and abandoned work, and record observed intervention reasons and count coverage alongside the launch totals. [Architecture audit and decision owners](backlog/414.md)

The [prospective pilot and setup instructions](../docs/agent-workflow.md#set-up-delivery-evaluation) enroll newly approved contracts on main before the delivery evaluation and retain unfinished work in its denominator.
