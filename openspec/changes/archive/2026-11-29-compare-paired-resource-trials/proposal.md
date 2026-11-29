## Why

The existing local-index comparison forces the baseline into scan mode. Engineers comparing two releases under identical cache settings need paired times and attributable resource measurements for the same verified responses.

## What Changes

- Measure two release binaries on a pinned Zustand journey with equal cache controls and alternating order.
- Add per-process CPU and peak memory observations on macOS, declared units and scope, and a same-binary control.

## Capabilities

### New Capabilities

- `paired-resource-measurement` compares equivalent, graded public retrieval journeys.

## Impact

Extend the benchmark runner and reporting from #237. Keep production Rust, native CI and the frozen search oracle under their existing owners.
