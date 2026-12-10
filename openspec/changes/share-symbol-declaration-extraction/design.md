> Migration record. Current builds use registered Tree-sitter declarations and shared binding analysis. [Retirement evidence](../archive/2026-12-07-remove-oxc/tasks.md)

## Extraction boundary

Keep parser-specific code behind a shared declaration extraction boundary. Have exact symbol search and file and directory outlines use the same classification and traversal for overlapping JavaScript and TypeScript declarations. Reuse Python's existing definition traversal through that boundary. Keep syntax recovery, source identity and per-tool projection explicit. Keep Oxc semantic binding for verified references and call relationships.

## Existing projections

The original CLI and MCP replay covers UTF-8 and CRLF in TypeScript and Python. Both TypeScript views identify the same ordinary named functions and direct methods. Lookup includes plain and nested bindings in its existing scope. Outline includes quoted members in its existing scope. The projection preserves each tool's source ranges, ordering, ownership, omission reporting and bounds. Warm and cold lookup must agree and linked worktrees continue to read their own current source. [Frozen responses and original sources](cases.json)

## Delivery check

Run the frozen fixture via CLI and MCP and compare exact source and coordinates with the original. Replay a linked-checkout edit and use wrong coordinates or ownership as a negative control. Run existing JavaScript, TypeScript, Python, browse, relationship and stdio tests. Keep parser dependencies and public protocol unchanged.
