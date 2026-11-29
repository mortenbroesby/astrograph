## Why

Astrograph can regrade historical runs, collect a fresh agent trial and replay macOS process measurements. Each operation currently requires finding a different script, and the scripts take different kinds of records. [The runner inventory](https://github.com/mortenbroesby/astrograph/issues/237) identified five working per-script interfaces and a historical regrader without an argument parser.

## What Changes

Provide one documented Python entrypoint for listing benchmark tasks, running supported workloads, replaying results and comparing compatible evidence. Route calls to the existing implementations, preserving their actual output and failure status. Expose whether an operation launches a client and what inputs it accepts.

## Capabilities

### New Capabilities

- `benchmark-entrypoint` lets a developer or agent select an existing suite and operation without reverse-engineering its script.

## Impact

Initial coverage includes historical deterministic measurements, the native client and the paired resource study. Historical scripts, records and grading behavior remain supported. The catalogue uses the standard library.
