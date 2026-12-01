## Context

The runner treats every acceptance criterion as mandatory and every integrated dependency as complete. The #372 qualification protocol couples a required stop to a required comparison. A successful review of qualification must preserve the outcome that actually occurred. See [the approved contract](https://github.com/mortenbroesby/astrograph/blob/7b6f3cc5/engineering/tasks.json#L1353-L1379).

## Goals

- Record an independently verified stopped qualification and keep the comparison ineligible.
- Catch declared launch problems before running a budgeted role.
- Preserve concurrent ownership, enforce precise scope, and make the next allowed action visible.
- Keep exact-candidate CI and independent evidence checks at the integration boundary.

## Decisions

1. **Start with the qualification gate.** Replay #372's published observations in a disposable fixture. Freeze the qualifying and stopped outcomes in the reviewed contract. Prefer two narrow contracts and existing dependency machinery if it can express the distinction. If a dependency needs an outcome to remain ineligible after a stopped qualification integrates, use a small allowlisted verifier outcome bound to that candidate and contract. Existing unconditional dependencies keep their current behavior. A stopped run proves the stop procedure and records the observed answers. The comparison and its cost claims require their own evidence. Test the positive case, stopped case, and unsupported savings case before introducing a general conditional workflow.
2. **Check prerequisites at launch.** Resolve approved tools and criterion-specific inputs under the actual sandbox before recording a charged worker attempt. Separate mechanical launch checks from adjudication by the independent verifier. Persist sanitized reasons and bound retries. Reuse authenticated local receipts and their provenance checks. An infrastructure check must not offer a way to reset a substantive review budget.
3. **Use one scope rule at both boundaries.** Treat a literal file as an exact match and a directory scope as a slash-delimited subtree. Keep the claim base, integration base and approved acceptance pins distinct. New contracts pin narrow stable acceptance inputs. Keep broader scheduling references in alignment metadata.
4. **Explain before mutating.** Reuse the selector and receipt checks for a read-only explanation of eligibility and recovery. Include the responsible claim or dependency, candidate and remote PR identities when available, and the next valid action. Represent missing remote evidence explicitly. Keep ownership, review, merge and archival transitions in the trusted controller.

## Risks and verification

- A stopped qualification could accidentally satisfy a measured comparison dependency. Exercise selection after both approved outcomes and replay missing, wrong-candidate and unsupported-claim evidence.
- A preflight might work outside the sandbox but fail for the actual role. Exercise a readable prepared fixture, an inaccessible fixture and a missing executable with the native role policy. Verify that substantive reviewer failures still consume budget.
- A scope adjustment could admit conflicting writes or weaken pinning. Test the same-file race, file versus parent directory, sibling prefix, a harmless scheduling edit and a changed acceptance document.
- An explanation could become stale or imply authority. Compare its output with the actual transition for the same inputs and verify that the command leaves Git, claim state and PR state untouched.

Measure launches to reach a verdict, verifier reruns, operator interventions and elapsed time on the same before-and-after fixtures. Record failures, stopped outcomes and unavailable counters. The historical ledger describes the friction and cannot on its own establish a change in throughput.
