## Context

The [retirement merge](https://github.com/mortenbroesby/astrograph/pull/571) at `09324ce50cf0b2ccad1bae0f5a8c8e910549f79c` removed the old dependencies. The [historical native evidence](../archive/2026-12-10-host-declaration-migration-evidence/tasks.md) established executable, source and cache provenance before the cutover. Current qualifying pull requests still compile that older executable for their comparison.

## Decisions

1. Pin the verified retirement merge as the comparison producer. Build it on the existing native runner with its own locked dependencies. Reject the old parser crate family in candidate or producer lock data before the comparison build.
2. Keep the existing Unicode and CRLF fixture and the same verified key, payload and checksum assertions. The new producer emits key `0491b02cd7ce0ee44ebb33958eaeb20b0d26e5b5b821a212151c081e8e8e2991` and checksum `68ee8727c5eaab1a7f0d1c47e5450763c269b4f64d7923115c40beaa53d76694`. Its payload matches the independently labeled source span. Preserve the existing fixed older row regression in the worktree suite.
3. Derive whether to expect a rebuild by comparing the independently seeded producer row with a fresh candidate cache row. Check the subsequent shared-cache reuse or upgrade, warm reuse, scan-only equality and old-row preservation. Retain the same native architecture checks, grammar corpus, statement continuations and deliberate byte-coordinate shift.

## Risks and verification

Run the cache and outline replay on the exact candidate and verify the source coordinates independently. Check the candidate and producer dependency graphs, and verify that the shifted binary still fails for the same reason. Keep the selected producer and both binary digests in the hosted logs.
