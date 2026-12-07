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
