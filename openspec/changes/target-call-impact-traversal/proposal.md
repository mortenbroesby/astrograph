## Why

In the [#735 reproduction](https://github.com/mortenbroesby/astrograph/issues/735#issuecomment-7715185717), renaming a caller changes whether it appears before the shared visit limit. In 2.4.0 both large queries are partial with zero unresolved relationships. A developer can miss the only consumer even though all distracting files contain just constants and an empty export.

## What Changes

- Spend fewer AST visits on provably inert syntax in call impact. Keep the four million visit default.
- Allow developers to remove the AST visit cap explicitly for one query and disclose the active policy.
- Check exact routes across filename orders, genuine exhaustion and independent limits.

## Capabilities

### New Capabilities

### Modified Capabilities

- `verified-call-impact` gains targeted traversal and an optional uncapped visit policy.

## Impact

The Rust impact analysis, CLI, MCP schema, developer guide and tests change. Other queries retain their budgets. The original field report about 532 unresolved relationships needs separate evidence.
