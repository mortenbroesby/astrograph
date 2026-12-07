## Why

A developer may call a function through an installed local workspace package. In the pinned coding fixture, the package's public subpath selects a different implementation after its manifest changes. Fixing the stale implementation leaves the executable test failing. Astrograph verifies the relative import control and reports the package call as unresolved.

## What changes

- Resolve existing named call evidence through one exact installed local workspace package subpath.
- Verify the live package export and directly exported final function in the active checkout.
- Preserve exact call, export-manifest and destination evidence. Surface unsupported or ambiguous package targets explicitly.

## Capabilities

- New `local-workspace-package-exports` requirement for existing verified call navigation.

## Impact

Use the existing checked file, JSON, semantic and response mechanisms. The operation reads the checkout and its installed local workspace package link. It performs no installation, external dependency retrieval or network lookup.
