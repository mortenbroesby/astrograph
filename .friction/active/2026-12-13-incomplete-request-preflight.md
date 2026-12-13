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

Use [the full request check](../../openspec/changes/verify-complete-benchmark-request/tasks.md) before reservation. Replay all three mutations and a matching control. Require zero reservations for every rejection and zero inference for the suite.

## Resolution

Open until independently replayed. Keep the four consumed slots closed.
