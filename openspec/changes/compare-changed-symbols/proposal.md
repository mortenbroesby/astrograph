## Why

After a local edit, a developer needs to know which named implementations changed before deciding which relationships to inspect and which tests to run. Astrograph already returns exact current symbol evidence. Its present comparison covers verified call edges, while symbol search requires separate searches on committed and edited versions.

## What changes

- Compare named declarations in one tracked file between the active checkout's committed HEAD and current source.
- Show added, removed and modified named functions in TypeScript and Python, including eligible direct Python methods identified by their owning class.
- Return the specific declaration evidence for each version, and disclose ambiguous keys, unsupported syntax and omitted evidence.

## Capabilities

- New `changed-symbols` capability shared by CLI and MCP.

## Impact

Reuse registered Tree-sitter declarations and the existing verified committed-file read. Use one tracked file per request. A rename appears as a removal and an addition. Relationship traversal and repository-wide discovery retain their own operations.
