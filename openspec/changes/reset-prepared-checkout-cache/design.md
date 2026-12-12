## Context

Explicit preparation records an exact canonical root and a physical
checkout identity. Searches share derived rows keyed by source content,
parser and extractor identity. A search can queue content for a worker
that opens its cache only after a response is flushed.

## Decisions

- Select a current registered root and verify its physical identity.
  Publish the reset in the existing inventory database with one atomic
  transaction. Refuse a stale, missing, disabled or unavailable selection
  without changing another registration.
- Use a fresh checkout generation at reset. Keep the existing shared
  namespace for roots that have not been invalidated. Scope newly saved
  records by the selected generation while leaving other roots'
  content-keyed records reusable.
- Capture the generation before retrieving or preparing. Bind pending
  cache publications and inventory registration to that captured
  generation. A delayed worker must use its captured namespace or discard
  its work. Metadata publication must match the current generation inside
  the same transaction. Fail closed to live source if generation state
  cannot be read safely.
- Keep live source validation, paths, line and byte ranges, response limits,
  contained cache directory and disabled-cache behavior. Use existing
  `prepare-index` and the normal MCP search and source operations.
- Keep derived shared content available to other checkouts. A reset reports scoped invalidation. Retiring hidden generations is
  separate storage maintenance.

## Qualification

Use same-name linked TypeScript worktrees with shared and divergent content.
Refresh one after a same-size edit, assert exact bytes and coordinates
through fresh CLI and MCP, and show that a sibling remains warm. Pause an
in-flight query at its output and swap the generation before releasing it.
Prove that old bytes are never published into the current generation or its
inventory metadata. Exercise a stale replaced directory, disabled and
unavailable storage, repeated reset and a duplicate in-flight attempt.

Use the pinned [fixture bytes and labels](baseline.json#L1) when recreating
the inventory journey. The initial Git commit uses author Astrograph
Fixture, address fixture@example.invalid, dates 2026-01-01T00:00:00+00:00,
and message “Pin same-name checkout source”. Verify the fixture commit
before creating a detached linked checkout. Start with one private empty
cache, prepare both sides, and warm the sibling with the lexical and
declaration queries. Edit the target using the recorded same-size source.
After reset, prove that target reuse starts cold, the sibling still reuses
its rows, and a fresh CLI and MCP agree with the labelled source ranges.

For the negative, pause result delivery before the prior query can publish.
Reset the captured root, then release the response and inspect the active
generation and inventory. Repeat with an overlapping preparation and
with a path replaced by an unrelated Git directory. A successful response
under a stale generation must leave the active counts and generation
unchanged.

Scope the existing content keys rather than creating a second retrieval
path. An explicit generation key must include the canonical checkout,
the captured physical identity and its reset counter so independently
reset checkouts cannot reuse one another's rows. Keep the existing key
format for the default shared generation. Attach the captured generation
to the pending search batch before the first cache read, and carry it
through response flushing. Capture it before explicit preparation opens
its write index. The active generation must survive invalidating a
registration and remain in effect after the same checkout prepares again.
A different filesystem identity at the same path must have an independent
lifecycle. The inventory update must compare the captured generation
inside the same SQLite transaction that publishes the registration. Work
retained from the prior generation may leave retired rows, but it may
never write to the active generation or publish an active registration.

Measure sibling reuse within one exact installed build before and after the
target reset. Existing cache keys include Cargo, grammar and extractor
build inputs, so reuse across revisions follows the existing cache format
and is outside this reset check. Scope lookup for retrieval must use the
same private-cache and checkout containment checks as ordinary content
access. Inventory browsing from an ancestor remains read-only.
