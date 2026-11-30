## 1. Approve and freeze

- [x] 1.1 Reconcile the original claim. The controller archived the exhausted #338 claim under the [owner’s authorization](https://github.com/mortenbroesby/astrograph/issues/167#issuecomment-7289046284). Both panels and the verifier’s outcome remain in the historical record.
- [x] 1.2 Approve a distinct evaluation contract with scoped write roots and independent review. Pin the protocol, generator, source views, exclusion rules, seed, grader and negative controls; obtain the first external receipt.
- [x] 1.3 Obtain the generation-start receipt and independently witness private generation against the fresh challenge. Preserve the signed-off observation, custodian-only manifest and packet receipt with both exact ordered reader inputs.

## 2. Collect blinded evidence

- [x] 2.1 Obtain the dispatch-start receipt and independently record each isolated session's exact model-visible input and provider completion. Log failed and replacement attempts.
- [x] 2.2 Seal each completed output before comparison or scorer replay. Verify both seals and preserve disagreements.

## 3. Replay and report

- [x] 3.1 Run the frozen anchor scorer on the same cases; recompute all report counts, cross-tabs and denominators.
- [x] 3.2 Independently replay chronology, hashes, blinding, scoped source and missing/altered-receipt, leaked-label, shifted/fabricated and out-of-view controls. Fail closed on missing evidence.
- [x] 3.3 Link the independent evidence to #299 and record how the result affects the prerequisite for #225. Keep grader adoption and any historical policy decision separate.

## Witnessed successor result

The [calibration report](../../../benchmarks/citation-recalibration/README.md#observed-result)
links nine prospective checkpoints and the post-comparison wire custody
receipt, and records the 24-case replay, the
individual and agreed grades, all denominators and rejection controls.
The [public result](https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-7293275164)
preserves the historical verdicts. The controller integrated [#363](https://github.com/mortenbroesby/astrograph/pull/363)
after independent exact-head review and
[passing CI](https://github.com/mortenbroesby/astrograph/actions/runs/46527332006).
The calibration prerequisite for #225 is complete.
The [implementer attempt](../../../benchmarks/citation-recalibration/witnessed-attempt.md)
preserves the original synthetic checks and failed preflight.
