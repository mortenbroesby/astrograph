## Why

Aggregate result-token counts on Astrograph’s directed sessions masked an increase in the Astrograph-only group. A verified private trace join separated delivered responses by their actual runtime operations, including 16 operations observed before their visible parent. The portable replay does not yet expose that attribution on demand.

## What Changes

Add an optional read-only attribution view to the existing private replay. Reconcile delivery totals with historical call records, keep mixed/unmatched outputs visible and report evidence limitations. The change uses already captured sessions and the existing pinned tokenizer.

## Capabilities

### New Capabilities

- `runtime-delivery-attribution` links Astrograph and shell operations to model-visible result costs.

## Impact

Limited to the benchmark harness, deterministic tests and sanitized evidence for #225. No model sessions, product changes or production counters.
