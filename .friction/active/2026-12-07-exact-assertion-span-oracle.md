# Freeze exact source boundaries before implementation

## Observation and evidence

The assertion contract named the Zustand assertions at lines 342–346. Early passing replays checked whether the excerpt contained the label. The first independent verification required equality with the labelled interval and rejected the candidate returning lines 342–350. The accepted replay then checked both endpoints and demonstrated that the stronger oracle rejects the wider excerpt. [Product delivery and exact replay](https://github.com/mortenbroesby/astrograph/pull/573)

## Impact

The rejected verifier used 133 seconds, and the focused correction attempt used 148 seconds before fresh CI and review. Across this contract the controller recorded three implementation attempts and two verifier attempts, totaling 1,044 seconds of worker runtime. The correction ran under the existing claim.

## Context

- Scope: assertion excerpt selection and independent verification
- Task: [Astrograph #573](https://github.com/mortenbroesby/astrograph/pull/573)
- Revisions: `10e5dda5` rejected, `8e7f1ae2` accepted
- Paths: `src/search.rs`, `tests/test_lexical_excerpt_selection.py`, `openspec/changes/archive/2026-12-07-select-test-assertion-evidence/cases.json`
- Category: acceptance evidence
- Severity: medium

## Hypothesis

The source labels recorded exact coordinates, while the initial checker treated containment as sufficient. [Related evidence inventory note](2026-11-29-verifier-local-evidence-inventory.md)

## Improvement and validation

Pin whether each required source interval needs exact equality or containment before implementation. Use a valid wider excerpt as the negative case when equality is required. On the next source-evidence contract, compare whether the first implementer replay and the independent review evaluate the same interval predicate and record any retry.
