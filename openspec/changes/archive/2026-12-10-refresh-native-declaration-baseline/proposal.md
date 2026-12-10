## Why

Astrograph ships the registered Tree-sitter engine and its own binding analysis. The native declaration workflow still builds the pre-cutover executable on every qualifying run. The parser retirement should cover this live CI build as well as the product.

## What Changes

- Build the verified post-retirement Tree-sitter revision as the native comparison producer.
- Verify its cache row and prove candidate reuse or migration according to the observed cache key.
- Preserve the original migration and old-cache evidence, the frozen syntax corpus, both native builds and the shifted-coordinate failure.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `declaration-migration-verification` uses a maintained parser baseline for automated comparison and retains evidence for the original migration.

## Impact

The native evidence script and its workflow labels change. The tool interface, parser behavior and required CI gates retain their current scope.
