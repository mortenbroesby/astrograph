# Implementation

The first planned component locates named TypeScript function declarations. Its source ranges must recover the exact declaration from the file, including when multibyte characters precede it or two declarations share a line.

The parser and index design are open. As components take shape, document their ownership, dependencies, and invariants here. Link to the [decision log](../architecture/adrs.md) for choices that affect other components.

## Source and index lifecycle

Index each file from a single byte buffer. Store half-open UTF-8 byte ranges and derive display lines from that same buffer. Before serving an excerpt, verify the file fingerprint. On mismatch, invalidate its records and ask the caller to retry or serve a verified fresh result. Publish a rebuilt file’s records together. Removing or renaming a file retires its previous path. Two linked worktrees with different edits require distinct live views.

Scope discovery to the selected checkout, honor ignore rules, exclude repository metadata and avoid following links outside the root. Distinguish an unreadable file from a query with zero matches. Start with explicit refresh and on-read validation. Measure edit-to-visible time before adding background maintenance.

## Ranking and context assembly

Keep identical names in different files as distinct candidates. Use stable tie-breaking so benchmark changes are reproducible. Next evaluate identifier splitting and lexical scoring on concept queries. Add semantic candidates only in an experiment with the lexical scorer held fixed. Require an observed source location for a reference edge and identify file imports separately.

Deduplicate overlapping ranges before budgeting. Prefer a signature for orientation, expand to a body for behavior, and carry enough provenance to reopen either. If a function exceeds the budget, mark the excerpt as partial and offer the remaining range. Record discovery, parsing, ranking, assembly and transport times separately.

[Performance and quality protocol](benchmarks.md)
