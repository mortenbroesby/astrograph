## Why

A developer can find a current declaration and inspect its verified incoming callers. To explain what a selected function does, the next step is to identify the declarations it calls. The existing public call hierarchy accepts only the caller direction. [Competitive code intelligence intake](../../../engineering/backlog/458.md)

## What Changes

- Add a depth-one outgoing view to the existing public call hierarchy for supported JavaScript and TypeScript declarations.
- Include exact evidence for the call and destination. Report unresolved or unsupported selected calls explicitly within the response budget.
- Expose exact declaration lookup in the installed Astrograph Codex launcher so the same client can locate a known definition and inspect its outgoing calls.

## Capabilities

### New Capabilities

- `direct-callees`: Find verified direct callees of a selected function in the active checkout.

### Modified Capabilities

None.

## Impact

Reuse the current Oxc binding and direct call analysis. Extend the existing MCP call hierarchy instead of adding a second traversal engine. Preserve its incoming behavior and its limits. Reference and impact traversal remain follow-up workflows.
