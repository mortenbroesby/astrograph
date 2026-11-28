## Why

A developer can edit a declaration between discovery and a selected read. An agent needs to know whether it can still cite the selected source.

## What Changes

Bind selected reads to the discovered source and report a stale handle when the bytes change.

## Capabilities

### New Capabilities

- `selected-source`: Read a selected declaration and detect intervening edits.

### Modified Capabilities

None.

## Impact

Stage 1 Rust retrieval and its public adapters. This proposal supplies a bounded slice for issues #175 and #180. Implementation awaits an approved engineering contract.
