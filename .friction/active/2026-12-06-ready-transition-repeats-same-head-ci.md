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

## Recurrence on #524

The ready transition repeated all three engineering jobs on `7373cad5a6a857c017f6779588cc32e912f9ad9a`. External review had completed with no findings while the second verify and Rust jobs were still running. The controller refused merge readiness until the second run passed. The second verify job took 2 minutes and 15 seconds and the Rust job 2 minutes and 27 seconds. The first independent review was sufficient after the new run passed. [Draft CI](https://github.com/mortenbroesby/astrograph/actions/runs/47622086948) · [Ready CI](https://github.com/mortenbroesby/astrograph/actions/runs/47622676264) · [Merged PR](https://github.com/mortenbroesby/astrograph/pull/524)

## Recurrence on #585

The reviewed head `e742603361cdacc98e0f6db4e2f49958a5a2c604` remained fixed when the draft was marked ready. The ready transition produced a second run 14 seconds after the first was created. GitHub cancelled the first run after 29 seconds. This records a cancelled setup cost rather than two completed suites. The ready run passed Linux and both macOS architectures and supplied the controller evidence. [Cancelled draft run](https://github.com/mortenbroesby/astrograph/actions/runs/47776854154) · [Ready run](https://github.com/mortenbroesby/astrograph/actions/runs/47776887491)

## Recurrence on #633

The draft and ready engineering runs both targeted `32bf6d7a12373d1528f61f22f118ae989ac00ddf`. The ready transition cancelled the draft run about 2 minutes and 44 seconds after its creation. Exact-head verification resumed on the replacement run without another review request. [Draft run](https://github.com/mortenbroesby/astrograph/actions/runs/48644913760) · [Replacement run](https://github.com/mortenbroesby/astrograph/actions/runs/48645371539)

For new reviewable candidates under [#474](https://github.com/mortenbroesby/astrograph/issues/474), use the ready PR path so hosted CI and independent review can start together. Keep drafts for incomplete work. When an existing draft becomes ready, use the replacement run tied to the same head and continue from its actual state. Compare run counts on the next ready-first delivery. The underlying draft transition still launches a replacement run.
