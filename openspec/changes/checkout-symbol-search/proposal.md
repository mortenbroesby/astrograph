## Why

A developer with an exact symbol name should be able to find its definition without first learning the file path. MCP already finds TypeScript declarations across the checkout, but the CLI cannot perform the same search and a bounded MCP result can hide another definition without indicating the omission.

## What changes

- Expose the existing checkout-wide TypeScript symbol search in both CLI and MCP.
- Report when multiple exact declarations match, including when a limit hides some of them.
- Keep exact paths and coordinates so a developer can open the selected definition after an edit.

## Capabilities

- **Modified capability** — `exact-declaration` gains a checkout-wide exact-name workflow.

## Impact

The Rust declaration search and the CLI and MCP adapters change together. Python symbol search remains a follow-up that can reuse the existing outline parser.
