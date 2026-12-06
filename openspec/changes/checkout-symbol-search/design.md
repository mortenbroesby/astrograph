## Current behavior

On the merged #531 product, unchanged through the #533 evidence merge, a five-file fixture put two functions named `settleOrder` in TS and TSX files, a third TypeScript file called it, and two files had same-named JavaScript and Python definitions. Exact MCP declaration search returned the two TypeScript definitions, and a same-session rename removed the old match. With one result allowed, MCP returned one definition with complete source coverage and no omission indicator. The CLI currently requires the path for exact lookup.

## Implementation boundary

Reuse the Oxc declaration extractor, current-source checks, private cache and file eligibility. Both adapters call the same checkout-wide exact-name search. Retain deterministic checkout-relative path and byte order. Distinguish the scan being incomplete from the response dropping matches. Only report an exact total when the scan establishes it. Fit metadata and exact source rows into the existing serialized response policy. Keep known-file lookup, default lexical search and session selection behavior working.

## Verification

Build a small hermetic fixture with two exact TypeScript declarations, a call-only file, a differently cased name and an ignored declaration. Independently label both source intervals before changing code. Verify adapter agreement, an exact glob query, explicit omission when one row fits, a byte-budget case, a missing name and current source after a rename in one linked checkout. Exercise the installed Codex journey from name to current source. A same-name wrong-file or shifted-coordinate result must fail the oracle.
