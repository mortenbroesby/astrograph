## Context

Four frozen queries recovered two Canvas TV hops. A ranking adjustment cannot recover an eligible file the scanner never considered.

## Goals / Non-Goals

Produce a reproducible benchmark record for each missing step and a reviewed recommendation for the first product change.

## Decisions

Use the existing pinned Frontend Lab exporter, oracle and public stdio runner. Capture candidate eligibility, pre-limit rank, selected span and serialized size with benchmark-only instrumentation where needed. Freeze independent labels before modifying retrieval. Keep unknown causes explicit.

## Risks / Trade-offs

Instrumentation could change ordering. Compare public responses with the uninstrumented baseline.
