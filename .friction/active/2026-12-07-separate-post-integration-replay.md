# Separate candidate verification from post-integration replay

## Observation and evidence

The first independent ranked-symbol review passed three criteria. It held the remaining criterion because the frozen sentence required an installed replay on the candidate and a repeat on merged main. The controller requires an accepted report before integrating. [Ranked symbol delivery](https://github.com/mortenbroesby/astrograph/pull/577)

## Impact

The controller needed another verification attempt even though the installed candidate and native CI evidence passed. The two check stages depend on different revisions.

## Context

- Scope: pre-integration verification and merged-tree replay
- Task: [#577](https://github.com/mortenbroesby/astrograph/pull/577)
- Revision: `3a37a3b2`
- Paths: `engineering/tasks.json`, `openspec/changes/rank-symbol-names/tasks.md`
- Category: acceptance scope
- Severity: medium

## Hypothesis

One frozen criterion joined checks that run on different sides of integration. The verifier evaluated the future repeat as a missing candidate observation.

## Improvement and validation

The cache contract pins only the candidate replay. Its OpenSpec story keeps a separate required replay after integration. Check that the first cache verifier can grade the candidate, then check off the merged-tree replay after the actual merge.

## Workspace importer recurrence

Both independent attempts on `f48d7ba3` accepted the pinned product cases and
exact-head CI. They left criterion 3 unverified because its final sentence
included a repeat on merged main. The two attempts used 253.4 verifier
seconds. [Product PR #600](https://github.com/mortenbroesby/astrograph/pull/600)

[PR #601](https://github.com/mortenbroesby/astrograph/pull/601) admitted the
exact successor with one pre-merge criterion and preserved the required
post-merge OpenSpec task. The original candidate and rejection receipts remain
archived. The successor passed independent verification on its first attempt. The
locked install from merged main then passed the separate OpenSpec replay.
