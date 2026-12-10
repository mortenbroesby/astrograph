## Why

The Restart trace identifies the exact held-input helper and returns its current declaration. When a different scope declares a function with the same name, neither adapter can use the returned destination to select that exact helper for a second lookup. [Installed baseline](baseline.json)

## What changes

Return a reusable exact selection with eligible verified callee destinations using the existing outgoing lookup. The next lookup follows the declaration already verified by the first call. Omit optional selections before dropping verified source evidence at an existing size limit. [Same-budget baseline](budget-baseline.json)

## Capabilities

- Modified capability `direct-callees`.
