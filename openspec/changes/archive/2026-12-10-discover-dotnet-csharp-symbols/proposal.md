## Why

An agent investigating an ASP.NET endpoint can find its registration with text search, but cannot currently navigate by C# declaration name. The pinned eShop workflow makes that gap concrete and advances the .NET milestone in the existing Tree-sitter epic.

## What Changes

- Discover C# classes and class methods through the existing symbol search, named-file lookup and file outline.
- Reopen exact source, including the route and project references, using the existing bounded read workflow.
- Preserve explicit uncertainty for ambiguous matches and malformed files. Verify freshness from cold and prepared indexes in linked worktrees.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `declaration-language-support` adds syntactic C# class and class method discovery.

## Impact

The Rust declaration registry, its SQLite cache identity and file outline gain a pinned C# grammar and scoped declaration rules. Existing CLI and MCP operations and their help describe and expose the scoped results. Solution and project files use their existing explicit text read path.
