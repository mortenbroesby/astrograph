## Why

Agents with shell access need a way to retrieve Astrograph evidence directly from a checkout. The existing binary requires an MCP client to issue retrieval requests.

## What Changes

Expose one-shot search, occurrence lookup and import resolution on the native executable. Document the interface in built-in help and the README.

## Capabilities

### New Capabilities

- `direct-cli-retrieval` provides structured one-shot source retrieval.

## Impact

The native CLI shares retrieval operations with the existing stdio adapter. The comparative adoption study stays in the existing evaluation contract.
