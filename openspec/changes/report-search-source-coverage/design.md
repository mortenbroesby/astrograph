## Context

The pilot enumerates visible, nonignored files without following symlinks, filters by supported suffix, and rereads candidates before returning them. An eligible file can disappear, exceed the file read limit or contain non-text bytes.

## Goals

Distinguish a successful search that observed a gap from a complete no-match result. Keep the first text item decodable as the existing hit array.

## Decisions

Carry a per-call partial flag alongside hits in the typed retrieval result. Set it on an unclassifiable path, failed eligible source read, failed candidate reread or changed excerpt. Enumeration errors retain the tool-error outcome. Ignored files and unsupported suffixes are outside the declared scope. Ranking, hit limits and the per-excerpt size limit select results after the scan; source coverage describes reads within that scope.

Expose `structuredContent.source_coverage` with values `complete` and `partial`. For partial results append a short text notice for clients that read only standard MCP text content. Avoid listing unbounded skipped paths. Each call starts a new scan, so the status reflects the observations made during that call.

## Risks and verification

A complete scan is not a filesystem snapshot. Check empty, unreadable-only, mixed and repaired worktrees. Mutate the adapter to report complete for the mixed case and confirm the fixture fails.
