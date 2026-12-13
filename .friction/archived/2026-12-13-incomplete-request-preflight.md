# Incomplete request preflight

## Observation and evidence

All four [focused attempts](../../benchmarks/zustand-heldout/focused-tool-offer/results.md) passed offer checks but failed context validation. In an offline control using the same model, question, cwd and tool digest, `trial.verify_first_request` rejected a prefix before the environment, accepted skill text appended after its closing tag and accepted a changed developer message.

## Impact

Four consumed slots, 228,167 input tokens and 2,071 output tokens produced no valid profile comparison.

## Context

- Date: 2026-12-13
- Scope: first request and reservation
- Task: [#458](../../engineering/backlog/458.md)
- Revision: 85be0002878d0bd1db3efd5fa837f2d14ff6cf5e
- Paths: benchmarks/zustand-heldout/focused-tool-offer/trial.py
- Category: benchmark isolation
- Severity: high

## Hypothesis

The preflight checked a subset of the wrapper. Even the later trace check allowed changes outside the environment prefix and question.

## Improvement and validation

Use [the full request check](../../openspec/changes/archive/2026-12-13-verify-complete-benchmark-request/tasks.md) before reservation. Replay all three mutations and a matching control. Require zero reservations for every rejection and zero inference for the suite.

## Resolution

[PR #684](https://github.com/mortenbroesby/astrograph/pull/684) merged as `501368a6`. The real ambient control failed before reservation. All 14 tests passed on the merge. The first proposed freeze omitted the effective context and fallback metadata. The reviewer rejected it before validation. Two verifier attempts could not establish the full private capture and sandbox evidence. The third accepted the same candidate after read-only replay joined the private wire requests to their traces and the recorded probes. [Evidence and limitations](../../benchmarks/complete-request-preflight/README.md#retained-observation)

Other arms need fresh observations. The four consumed slots remain closed.
