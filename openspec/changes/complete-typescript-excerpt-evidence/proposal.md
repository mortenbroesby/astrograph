## Why

Current lexical retrieval ranks the relevant file first for two pinned Zustand
questions, then returns an incomplete multiline call or a TypeScript overload
signature. The pinned earlier synthetic expression misses at the same passage
boundary. Complete the selected evidence within the current result budget.

## What Changes

- Reopen a complete overlapping, explicitly queried call when its exact bytes
  fit the selected lexical passage's limits.
- For an exact TypeScript function name, select a bounded implementation
  following contiguous same-name overloads in the same scope when the
  implementation can be validated locally.
- Preserve file ranking, original excerpts when evidence is uncertain, and
  exact source in each linked checkout.

## Capabilities

### New Capabilities

- `typescript-excerpt-evidence`: Complete selected call expressions and
  TypeScript overload implementations within existing retrieval limits.

### Modified Capabilities

None.

## Impact

Shared lexical evidence selection and the registered JavaScript-family parser.
Both public adapters use the same path. The current ranking, cache model and
tool definitions stay in place.
