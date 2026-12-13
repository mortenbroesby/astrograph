## Why

The [repair pilot](../../../benchmarks/workspace-repair/pilot/README.md) stopped before an agent could edit the package. The custom loopback provider did not produce MCP attribution even when its display name and transport matched. A local probe using the client's built-in provider with a loopback base URL produced the missing field. We need to verify that the same launch can actually deliver the assigned tools and edit evidence.

## What Changes

Use the existing offer preflight to capture and replay the built-in provider locally. Check both complete requests and the intervening scripted tool results. Preserve historical replays and separate live attribution from local observations.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `grounded-journey-comparison` requires the local provider transition and observed tool delivery to be checked together.

## Impact

Only the existing workspace offer benchmark and its tests change. No credentials, real provider requests, scored reservations, pilot relaunches, product changes or permission changes.
