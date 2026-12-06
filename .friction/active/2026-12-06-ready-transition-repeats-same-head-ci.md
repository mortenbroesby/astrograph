# Marking a draft ready repeated verification on the same commit

## Observation and evidence

The initial Engineering verification run passed before independent verification. Marking the draft ready left the head unchanged and triggered the same Rust, OpenSpec, and verify jobs again. The controller used the new run for merge eligibility. [Initial run](https://github.com/mortenbroesby/astrograph/actions/runs/47609189744) · [Ready run](https://github.com/mortenbroesby/astrograph/actions/runs/47609740621)

## Impact

On this PR, the second verify job ran for 2 minutes and 27 seconds. External review ran in parallel. The two jobs repeated verification on the same head and therefore added CI work even when their elapsed times overlapped.

## Context

- Date 2026-12-06
- Task `find-bounded-call-impact` on [#512](https://github.com/mortenbroesby/astrograph/pull/512)
- Submitted revision `706a03bce909ebe2e2b2233563f71b8d0aca8dac`
- Paths `.github/workflows/engineering.yml`, `engineering/controller.md`
- Category repeated CI
- Severity low

## Hypothesis

The engineering workflow treats the ready transition as a fresh trigger even when the head has already passed the same checks.

## Improvement and validation

Compare the readiness transition on unchanged and changed PR heads. Preserve required checks and external-review activation. Measure time to merge eligibility and the number of repeated jobs.

## Resolution

The latest run passed and the claim integrated. Trigger behavior remains open for the harness owner.
