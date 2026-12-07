# Start the acceptance review with the installed evidence

## Observation and evidence

The first read-only cache candidate review checked the source and regression but found its installed product replay still running. Once the installed result was present, the follow-up reviewed the same commit, verified the receipt and replayed the initialized cache with writes disabled. [#579](https://github.com/mortenbroesby/astrograph/pull/579)

## Impact

A second review repeated candidate context on an unchanged commit. Marking the draft ready before its first workflow completed also left a canceled matrix check in GitHub’s reported checks and required recovery on the same candidate. The controller implementation also caught two local command mismatches while selecting the package's checks.

## Context

- Scope: Python declaration-cache verification
- Task: [#579](https://github.com/mortenbroesby/astrograph/pull/579)
- Revision: `ebd9ac00`
- Paths: `rust/tests/cache.rs`, `docs/rust-verification.md`
- Category: review preparation
- Severity: low

## Hypothesis

The parallel review request asked for acceptance before the required runtime receipt was available. The read-only environment could not produce a new cache, even though a prepared cache could be checked without writes.

## Improvement and validation

Use the relevant existing invariant and executable from the Rust verification guide. Supply the candidate's completed runtime receipt, frozen checkout and pre-populated cache before the next acceptance review. Compare reviewer attempts and elapsed time on the next contract.

## Outcome

The checkout-layout candidate needed one read-only source review. It started after the installed receipt and frozen fixtures were available, and it independently replayed the installed adapters. We also waited for both native matrix jobs to appear under their actual check names before marking the draft ready. The controller integrated the original reviewed head after its checks passed. [#581](https://github.com/mortenbroesby/astrograph/pull/581)

Keep the evidence handoff and the check expansion before the ready transition for the next native delivery. This is one follow-up measurement.
