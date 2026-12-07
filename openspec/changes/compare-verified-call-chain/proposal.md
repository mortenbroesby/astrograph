## Why

Current verified paths reveal where a call chain reaches in the active checkout. On the existing edit pilot, the current CLI and MCP can inspect the original and edited destinations independently. An agent still has to align those observations to see which links were added, removed or redirected.

## What Changes

- Compare one supported same-file call chain between the active checkout's committed HEAD and its live source.
- Report added, removed and demonstrably redirected links with exact evidence in both versions where applicable.
- Preserve stable links when only line and byte positions move.
- Use current Tree-sitter binding analysis and explicit scope and ambiguity under bounded output.

## Capabilities

### New Capabilities

- `call-chain-changes` compares a verified chain across a local source edit.

## Impact

Current call hierarchy analysis, checked local Git blob reads, a bounded CLI and MCP result, native schema verification and linked-checkout regression tests.
