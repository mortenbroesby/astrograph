## Why

Search results repeat field names and paths for every hit. Preserve the evidence a developer can inspect while reducing the tokens required to transmit a page of results.

## What Changes

Offer MUNCH v1 output for search results through the existing stdio adapter. Preserve the current JSON default for existing clients. Compare equivalent evidence before reporting savings.

## Capabilities

### New Capabilities

- `compact-search-output` defines selectable encoding and its compatibility and cost checks.

## Impact

Changes search_code request decoding, response assembly, byte-budget tests and documentation. Retrieval ranking and the representation of cached source records are independent of wire encoding.
