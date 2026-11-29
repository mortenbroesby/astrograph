# Function lookup

Proposed first milestone: given a local repository and an exact TypeScript function name, return each matching named function declaration with its repository-relative path, location, and source excerpt.

Two declarations with the same name should produce two distinguishable matches. A name with no matching declaration should produce an empty result. The stdio adapter exposes selection through `search_code` and verification through `read_selected`.

See the [selected-source capability](../../openspec/specs/selected-source/spec.md) for the accepted current-source and stale-handle scenarios.
