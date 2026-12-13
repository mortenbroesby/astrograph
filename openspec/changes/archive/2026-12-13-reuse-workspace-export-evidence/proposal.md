## Why

On `de232dd8`, adding unrelated package metadata made a previously successful outgoing call lookup fail. A developer inspecting a repeated use could also see only two of 45 references at the default MCP budget. Both operations copied the entire verified manifest into every row.

## What Changes

Keep the full manifest for the first occurrence of each verified binding. For repeated uses return the exact current top-level exports object when its span is certain. Keep every row independently readable and charge the actual emitted bytes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `local-workspace-package-exports` specifies the extent of manifest evidence on repeated callee and reference rows.

## Impact

Only existing CLI and MCP outgoing calls and live references change. A repeated excerpt can be the export map itself. Consumers must read the supplied coordinates and source. No new operation, eligibility rule, larger budget, historical comparison change or provider launch.
