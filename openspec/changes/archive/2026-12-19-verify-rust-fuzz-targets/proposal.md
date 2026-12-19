## Why

[Issue #947](https://github.com/mortenbroesby/astrograph/issues/947) calls for repeatable checks of strict configuration parsing and exact source ranges. A one-byte drift can corrupt every later citation.

## What Changes

Exercise the same in-memory decisions that serve import lookup and range reads. Keep original examples, bounded mutation runs and replay instructions together.

## Capabilities

### New Capabilities

- `rust-fuzz-verification` covers deterministic inputs and failure replay for these two decisions.

## Impact

The isolated fuzz workspace and dedicated engineering job use nightly. Existing stable builds, public interfaces and accepted configuration syntax remain unchanged.
