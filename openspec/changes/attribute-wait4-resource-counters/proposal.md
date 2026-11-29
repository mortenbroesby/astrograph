## Why

The matched release trials show wide elapsed-time variation even for identical binaries. The harness already waits for each server with wait4. On macOS that call returns scheduler and page-fault counters that the harness currently drops.

## What Changes

Record the available counters once per reaped process, with their lifetime boundary. Replay historical and new observations. Compare repeated trials of the same binary with source quality held fixed.

## Capabilities

### New Capabilities

- `paired-resource-counters` adds per-process context-switch and page-fault attribution to verified paired trials.

## Impact

Only the paired benchmark collector, a small counter study and its tests change. Acquisition and interpretation of source-read/hash counters remain with #230 and #238.
