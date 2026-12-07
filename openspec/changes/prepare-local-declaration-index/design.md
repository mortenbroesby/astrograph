## Context

The existing local declaration cache is populated by search after the response. Keys include the current content and parser. A cold CLI or MCP lookup can parse, and a fresh process can reuse records already populated by another client.

## Decisions

Use `astrograph prepare-index --root ABSOLUTE_WORKTREE` as an explicit one-checkout CLI operation. Reuse the repository walk, declaration extractor, validation and SQLite storage. Retain the current declaration-search language scope and its ignore rules. Use the existing per-batch caps of 4,096 files and 8 MiB. Count a compatible validated record as reused and a new record as prepared only once storage confirms it. Return an explicit partial or unavailable outcome when the scan is bounded, source cannot be read, or cache storage cannot be used. The result remains bounded with aggregate counts.

ASTROGRAPH_NO_CACHE, cache ownership, source containment and checkout selection still apply. Search independently verifies live bytes. Existing response-first automatic warmup and the MCP schemas remain in place. Per-repository deletion is a separate capability because content-derived records can serve more than one checkout.

## Verification

Start with empty private cache storage and independently labelled TypeScript and Python source. After preparing, start fresh CLI and MCP processes and require reusable current declaration records and exact byte parity with scan-only. Repeat after changing source while preserving its length and timestamp in one linked checkout. Also check invalid cache storage, disabled caching, ignored source and bounded partial coverage.
