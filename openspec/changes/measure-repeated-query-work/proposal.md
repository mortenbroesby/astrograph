## Why

The #290 same-release records use different query text at the cold and warm boundaries. They cannot determine whether the same Astrograph follow-up repeats expensive work. [Observed baseline and owner priority](https://github.com/mortenbroesby/astrograph/issues/238#issuecomment-7258006986)

## What Changes

Run one counterbalanced within-release macOS study with the same second query in each pair. Keep source correctness, cache state and observable time/resource boundaries explicit. Publish the full roster and a deterministic diagnostic.

## Capabilities

### New Capabilities

- `repeated-query-work` measures identical and changed query histories on one pinned Astrograph build.

## Impact

A narrow extension to the existing local-index runner reuses its source grader, fixtures, process lifecycle and wait4 collector. Product instrumentation remains with #230.
