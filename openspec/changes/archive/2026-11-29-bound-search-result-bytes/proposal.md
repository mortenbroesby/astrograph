## Why

A returned excerpt can fit the per-excerpt limit while its serialized tool result exceeds a caller's context budget. Quotation marks, line endings, paths and coverage notices all contribute bytes.

## What Changes

- Allow callers to request a byte ceiling for a successful tool call or discovery-error result.
- Preserve the longest ranked prefix that fits together with required metadata and a truncation notice.

## Capabilities

### New Capabilities

- `search-result-budget`: Bound the compact UTF-8 JSON tool result at the stdio adapter.

## Impact

Add an optional argument to the lexical pilot and exercise its boundary through stdio. Existing requests retain their output. This change implements the search-result budget slice of #175 and #180.
