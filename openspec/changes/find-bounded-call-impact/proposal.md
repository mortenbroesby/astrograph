## Why

Before changing a function, developers need to identify the callers whose behavior may depend on it. Direct caller lookup finds one hop. The shipped path query verifies a route when both endpoints are known. Neither discovers the upstream functions when only the changed declaration is known.

## What Changes

- Discover direct and second-hop callers of one exact, selected JavaScript or TypeScript declaration.
- Include one shortest verified route per caller, with the exact current call site and declaration at each hop.
- Distinguish an exhausted supported search from incomplete coverage and keep the result within the caller's response budget.

## Capabilities

### New Capabilities

- `verified-call-impact`: Discover bounded upstream callers from a known function using verified static call identities and current source evidence.

### Modified Capabilities

None.

## Impact

The CLI and MCP adapters share one query. The query reuses existing Oxc call analysis and source evidence. Exercise the installed Codex launcher and preserve existing caller, reference, and path behavior. The [Restart story](../execute-competitive-code-intelligence/tasks.md#3-explain-what-pressing-restart-does) continues to track agent citation completeness.
