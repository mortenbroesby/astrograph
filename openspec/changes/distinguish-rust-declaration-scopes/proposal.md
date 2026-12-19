## Why

In [#958](https://github.com/mortenbroesby/astrograph/issues/958) a search for a Rust method returns one apparent answer even when a trait signature, trait implementation and local function share its name. Agents need to see the alternatives and reopen exactly the one they selected.

## What Changes

- Extend Rust declaration discovery with scoped structural matching on the existing syntax tree.
- Distinguish same-name results by their enclosing declaration and source location. Some formerly unique answers become ambiguous.
- Preserve bounded work, partial coverage and stale selection refusal.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `declaration-language-support` gains Rust trait members, trait implementations and direct local functions.

## Impact

Rust declaration extraction, cache identity, outlines, lookup, search, selections, parser dependencies, tests and documentation change. No semantic dispatch, new tool or checkout-provided rule execution.
