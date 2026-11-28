# Function lookup

Proposed first milestone: given a local repository and an exact TypeScript function name, return each matching named function declaration with its repository-relative path, location, and source excerpt.

Two declarations with the same name should produce two distinguishable matches. A name with no matching declaration should produce an empty result. The command syntax and MCP tool schema are open.

See the [selected-source change](../../openspec/changes/verify-selected-source/specs/selected-source/spec.md) for the proposed current-source and stale-handle scenarios.
