# Resolve TypeScript overload bindings

## Why

In [#891](https://github.com/mortenbroesby/astrograph/issues/891) an agent can see an implementation but cannot select its binding to find callers. The released CLI reproduced this on a synthetic overload.

## What Changes

Recognize adjacent TypeScript signatures and a single body as one selectable function. Preserve individual declarations in outlines and reject competing owners.

## Capabilities

### Modified Capabilities

- `exact-declaration` selects the implementation.
- `semantic-references` follows the binding without counting signature declarations as reads.
- `verified-call-impact` verifies local and directly imported calls.

## Impact

Shared CLI and MCP analysis. No new dependency, type checker, import forms or scan limits.
