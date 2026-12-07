## Why

A caller can import a function through a module that explicitly re-exports it. The current import and call routes identify the use but cannot reach its implementation, even when every statement names a unique relative destination.

## What changes

- Follow one explicit relative named re-export through the current TypeScript checkout, including a renamed import and renamed export.
- Resolve the final named declaration and retain exact import, re-export, and destination evidence.
- Keep ambiguous and unsupported routes explicit, including dynamic or non-relative destinations and chain lengths outside the supported bound.

## Capabilities

- New `explicit-named-reexports` requirement for the existing verified import and call routes.

## Impact

Reuse the registered Tree-sitter parse, target uniqueness checks, source bounds and existing CLI and MCP operations. Repository-wide dependency indexing and package resolution remain separate capabilities.
