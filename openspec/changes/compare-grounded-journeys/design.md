## Context

The v1 report on PR #248 at 19fad1f4 contains pins, scorer_revision, provenance, attempts and derived groups. Each attempt identifies suite, client, question, trial, version, model, source_revision, source_sha256, artifact and timing_boundary. Available costs include elapsed_seconds and normalized_tokens.total. Failures carry verdict and reason. A published attempt omits the response text required to validate a citation. [Actual record producer](https://github.com/mortenbroesby/astrograph/blob/19fad1f406f172b2c45757448d4ca6a85016bcbd/benchmarks/measurement_replay.py)

## Goals / Non-Goals

Provide the deterministic decision layer that a reviewer can exercise offline. A passing quality gate alone cannot establish an empirical speedup. Repeated timed runs, live agent inference and longitudinal reporting use later suites.

## Decisions

Take a baseline and candidate with explicit conditions and an independently frozen expected set of task/repetition identities. For the first slice use the existing historical workload or a named, frozen subset. Avoid deriving the expected roster from the intersection of reports, which silently drops failures. Reject duplicates, extras, missing attempts or incompatible report versions. Preserve both records and their source artifact digests. The input artifact digests can differ between revisions while the oracle, source pins and workload match. Compare evidence against trusted artifacts using the existing scorer, or a verified replay of that scorer. A self-declared pass in an unverified report is insufficient.

Match by suite, question and scheduled repetition before comparing paired outcomes. Require common grader and label pins, corpus/source identity and workload/configuration controls. Identify the declared experimental difference separately. Distinguish historical records replayed from the same artifact from independent runs whose host or model identity cannot be established. Limit claims accordingly. Require equivalent duration boundaries and compatible token accounting for each corresponding cost comparison. Unknown model, environment or cost information never proves equivalence between separate experiments.

Check each matched attempt for a loss of correctness, including a lost pass offset by a different newly passing task. Score both original answers under identical rules. Record every failure, reason and available elapsed/token cost. Recompute all-attempt numerators over grounded successes and reconcile supplied group summaries. Retain nulls for incomplete numerators or zero successes. Report jointly passing paired deltas with sample count separately. Unknown metrics can coexist with a decisive quality rejection. Mark freshness, isolation or other invariants without workload evidence as untested. A gate can accept only its declared workload and invariants.

Emit versioned JSON with input identities, per-attempt verdicts, eligibility, missing fields, coverage, failures, all-attempt rates, paired deltas and the decision reason. Use exit 0 for successful quality evaluation with no regression, 1 for verified regression and 2 for invalid or incomparable required evidence. Explicitly label unavailable optional metrics in a passing quality-only comparison. Treat required evidence and comparison policy as frozen inputs to both conditions.

## Regression rehearsal and CI tiers

Use the three Codex tiny-unit-price attempts. Change the first response path to elsewhere.ts in a disposable copy, halve every elapsed duration, and grade using the original question and source bytes. The synthetic candidate gives 2/3 and 15.90 s per grounded success against baseline 3/3 and 21.20. Require exit 1 and the failed path verdict. Replay baseline again to prove isolation. Retain both sets, label injected durations, and exercise forged pass, omitted failed row and altered oracle as invalid evidence. [Original rehearsal](https://github.com/mortenbroesby/astrograph/issues/239)

engineering/gate.py already discovers tests/ on ordinary PRs. Put deterministic fixture, schema, scorer and decision cases there. Larger paired host measurements run on demand or on scheduled controlled hosts. Real agents and comparators run before consequential decisions under pinned settings and explicit budgets. Keep CI time noise out of pass criteria.

## Risks / Trade-offs

Historical provenance cannot qualify an unknown host for a real speed comparison. Synthetic data tests the decision rule and remains separately identifiable. Defer trend storage and statistical decisions until comparable real records exist.

## Migration Plan

Depend on integrated historical-measurement-replay. Add the comparison beside the existing replay entrypoint with literal commands for a read-only reviewer. Record the read-only verdict on the exact candidate before promotion.
