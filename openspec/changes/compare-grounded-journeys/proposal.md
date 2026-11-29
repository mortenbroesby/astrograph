## Why

A simulated candidate in #239 lost a grounded answer while its apparent seconds per grounded success fell by 25%. A decision based on that rate alone would reward a wrong citation.

## What Changes

- Compare complete sets of attempts from versioned benchmark records against a frozen workload and rubric.
- Run an inexpensive regression control through the existing deterministic PR gate and publish the decision, reasons and supporting pairs.

## Capabilities

### New Capabilities

- `grounded-journey-comparison` owns comparison eligibility, quality regression detection and cost reporting.

## Impact

Benchmark entrypoints, unit tests and documentation. Subsequent contracts own historical trends, real-agent comparisons and repeated performance experiments.
