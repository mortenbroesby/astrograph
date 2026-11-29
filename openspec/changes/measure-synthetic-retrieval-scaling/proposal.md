## Why

The paired Zustand study measured public retrieval boundaries on a fixed tree. A [follow-up pilot](https://github.com/mortenbroesby/astrograph/issues/238#issuecomment-7255993351) kept the corpus at 32,768 bytes and increased the file count from 8 to 128. The same declaration answer required 8 to 128 foreground parses on an empty cache. A reusable scale experiment can separate these two input dimensions and show which work survives a cache restart.

## What Changes

- Generate deterministic public TypeScript fixtures with an independently labelled declaration and irrelevant files. Vary file count at fixed aggregate source bytes and source bytes at fixed count.
- Capture source grades, public timings, native process counters, and available foreground parsing/reuse counts. Export raw observations and deterministic replay.
- Exercise a corrupted source citation and missing observations. Publish uncertainty and the limits of the scripted workload.

## Capabilities

### New Capabilities

- `synthetic-retrieval-scaling` compares measured work across controlled corpus shapes.

## Impact

Extends #238 using the paired measurement and source grading from #268. Uses the existing release and diagnostics. No new production counters, language support or timing-based PR thresholds are required.
