## Why

An empty worktree and a worktree containing an unreadable eligible source currently return identical empty search results. An agent needs to know when a local search observed a gap before relying on the absence of hits.

## What Changes

- Report observed source coverage on each successful lexical search.
- Preserve hits from readable files and expose a partial-coverage notice to text-only clients.

## Capabilities

### New Capabilities

- `search-source-coverage`: Distinguish complete enumeration and reads within the pilot's discovery scope from observed omissions.

## Impact

The Rust search result and stdio adapter gain coverage information. Existing clients can still decode the first content item as the hit array. This slice supports #175 and #180.
