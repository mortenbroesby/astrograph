# Local indexing and cache settings

Start the Astrograph MCP server with `serve --root ABSOLUTE_WORKTREE`. Codex and Copilot automatically share a lazy SQLite cache across sessions. Each process discovers its own live files and verifies excerpts before returning them. No target repository configuration file or indexing command is required once the client is connected.

For repeated JavaScript or TypeScript `find_call_impact` queries, keep the same MCP session open. It reuses syntax from the initial scan when the dialect and current file bytes match. It checks paths, imports and call evidence on every request. This memory is private to the session and expires on exit. The oldest records leave first under pressure. The limits are 1,024 entries, 64 KiB per record and 1 MiB of record data plus table overhead. Set `ASTROGRAPH_NO_CACHE=1` to bypass reuse. See the [single-session measurements](../benchmarks/local-index/compact-relationships.md#merged-session-replay) and [three- and six-agent edit comparison](../benchmarks/local-index/coordination.md#should-agents-keep-their-mcp-sessions-open).

After the first successful CLI or MCP source response is flushed, Astrograph prepares declarations and JavaScript and TypeScript import analysis automatically. It stores the canonical checkout path and identity in the private local inventory. Preparation considers up to 4,096 entries and 8 MiB of source. The CLI can take longer to exit while this work finishes. Connecting, listing tools and inspecting or resetting the cache do not start preparation.

Automatic preparation yields to a busy writer. Another request can retry. A recent preparation, including one with partial coverage, normally suppresses another full pass for five minutes. This delay only affects background work. Every query checks live source.

On Unix, fresh CLI and MCP `find_references` requests can skip binding unchanged files whose imports rule out a reference. Preparation can also retain bounded import syntax offsets for fresh readers. Each checkout reads its own files and resolves possible matches and re-exports live. A session can also remember work locally, up to 1,024 entries, 512 KiB of variable data and 16 KiB per record.

Preparation reports committed `relationships.written`, `reused` and `unprepared` separately from declarations. These counts describe import analysis, not reference coverage. Check `deferred` for space or publication limits and `evicted` for replaced inactive data. If import offsets were omitted for capacity, a later explicit preparation can restore them after pressure subsides. Offset repairs do not increase `written`. With `ASTROGRAPH_INDEX_STATS=1`, `shared_hits` reports how many files used prepared exclusions in a query.

The cache keeps two snapshots of up to 96 KiB each and one temporary file of the same size. Preparation gives current eligible facts priority over unused snapshot history, retaining older versions when capacity permits. It automatically replaces obsolete generations or inactive snapshots under pressure. Active sessions pin their data. If a sibling prepares a larger overlapping set, it can publish the complete union with the pinned shared records in the vacant slot, including earlier versions needed for a revert. New readers prefer that expansion even if the original agent continues querying. If the union cannot retain the prior records and ready offsets, or both slots are protected, preparation defers the update. A session that initially found no snapshot retries on later reference requests and can adopt a newly prepared snapshot while retaining its private work within the same limits. A session that already pinned a snapshot keeps that view. If a slot is busy, queries can continue live. A private 32-byte key at `~/.astrograph-auth/v1` authenticates these snapshots. Preparation creates it outside the checkout and cache. Keep this key private. Unsafe paths, unavailable keys or failed authentication cause live fallback. Use `ASTROGRAPH_NO_CACHE=1` to disable reuse.

| Platform | Default directory |
|---|---|
| macOS | `~/Library/Caches/astrograph` |
| Linux | `$XDG_CACHE_HOME/astrograph`, falling back to `~/.cache/astrograph` |

Astrograph creates the cache directory when it has delivered a result and has records to persist. Use an absolute `ASTROGRAPH_CACHE_DIR` to choose a different location outside the checkout. If storage is unavailable, searches use live source. On Unix, this fallback also applies when the default directory belongs to another user or grants access to group or other users. Set `ASTROGRAPH_NO_CACHE=1` in the server environment for scan-only operation, including when a cache directory is configured. Restart the client session to apply environment changes.

Use `astrograph prepare-index --root ABSOLUTE_WORKTREE` for an immediate refresh, even during the five-minute interval. The bounded command uses the same ignore rules, registered JavaScript, TypeScript, C# and Python scope, and content/parser keys as search. Its JSON result reports `written` only after storage confirms each row, `reused` for validated rows already present, and `unprepared` for unreadable, unparsable, or out-of-bound files. `status` and `source_coverage` are `partial` when the walk or source batch cannot be completed, and `unavailable` when caching is disabled or storage cannot be opened; those outcomes do not claim persisted records.

Use `astrograph list-prepared` in a fresh process to list the canonical roots registered by automatic or manual preparation. The inventory is persisted separately from content records and lists up to 100 roots in canonical path order, with up to 16,384 JSON bytes by default. Use `--max-result-bytes` to set the budget up to 1 MiB. The result retains whole rows in order and reports a lower bound on omitted entries. Roots longer than 4,096 UTF-8 bytes cannot be registered. An alias does not add a second entry. Preparation reports `inventory: "unavailable"` when registration fails or the root changes during preparation. Registration requires a filesystem that reports creation time for the checkout directory and its Git metadata when present. Removed or replaced roots remain in the response as `status: "unavailable"` with `selectable: false`; partial preparations retain their status while still identifying the live root. `omitted_at_least` gives a lower bound when registrations exceed the listing limit, and an available cache directory without a registry returns an empty inventory without creating one. Cache-disabled or unavailable storage returns `status: "unavailable"` without claiming an inventory.

A cold declaration lookup parses live supported files to establish syntax coverage. The bounded worker can reuse spans already extracted for that answer and fills other missing records after delivery. JavaScript, TypeScript, C# and Python declaration records are content- and parser-identity keyed, so fresh CLI and MCP sessions can reuse unchanged evidence. Each server accepts up to 8 MiB or 4,096 files per batch. A normal shutdown waits for accepted work. Later sessions can use committed rows after interruption. Set `ASTROGRAPH_INDEX_STATS=1` for foreground parse, scan and reuse counts on stderr. To clear all derived records, close the clients and remove the database files in the dedicated cache directory.

Each row's `relationships` is the six-field result of the last registered preparation for that checkout, separate from the declaration counts. A missing, interrupted, invalidated or unreadable receipt is `null`. Reset clears the receipt. This historical result does not guarantee current cache residency or source coverage. Queries still check current files and resolve relationships live.

`astrograph reset-index --root ABSOLUTE_WORKTREE` advances only that current registration's cache generation. Each successful reset creates a fresh private scope, including after inventory recreation. It preserves sibling registrations and shared records. The next source request starts rebuilding automatically. Run `prepare-index` for an immediate rebuild. The first lexical search rebuilds its records from current source. Missing, replaced, disabled, or unavailable selections return an explicit status without changing sibling scopes. Searches scan live source when the active cache scope cannot be read safely.

After a reset, preparation automatically recycles space from older private
declaration and lexical records for that checkout. Shared records, other
checkouts, the current generation and older untagged records stay intact.
SQLite reuses freed pages, so the files can keep their previous size.

Private readers and writers hold a shared lock while their database is open.
Cleanup skips a busy lock and retries on a later preparation. Missing or unsafe
storage can cause a live scan. Cleanup admits new batches for up to 50 ms
across both stores. A transaction already underway can finish later. Each
store allows up to eight transactions and 16 MiB of payload per preparation.
Each transaction covers up to 512 rows and 2 MiB, allowing one larger row
within the store limit.

Concurrent `prepare-index` commands sharing a cache take turns writing
declarations and registering checkouts. Each waits up to three seconds for
the writer. If the lock stays busy, the command reports `unavailable`.
The operating system releases the lock on process exit. Leave `prepare.lock`
in place while clients are running. Its presence does not indicate a busy cache.

Explicit preparation commits up to 16 distinct records together, with a
512 KiB serialized payload limit per group. Larger records commit alone.
If a reader briefly blocks a commit, explicit preparation retries after
rollback. It requests up to 512 ms of sleep across declaration groups
and up to 63 ms separately for registration. These limits exclude I/O
and scheduling. Registration rechecks checkout identity and reset generation.
If a group still fails, every affected path counts as `unprepared`, including
duplicates. Rerunning preparation can reuse earlier committed groups.
See the [preparation measurements](../benchmarks/local-index/prepared-edits.md#merged-preparation-replay) and [concurrent reader results](../benchmarks/local-index/mixed-preparation.md#merged-reader-contention-replay).

Live searches return their answers before background refill. Lexical and
declaration workers commit up to 16 records or 512 KiB at a time. Larger
records commit alone. If a group fails, the worker can still save later
groups. A future search reads current source and retries missing records.

Background declaration and lexical warmup independently skip their batches
if the corresponding writer is busy. The operating system releases each lock
on process exit. Leave `lexical.lock` and `prepare.lock` in place while clients
are running. Scheduling does not guarantee fairness.
Other SQLite clients, permissions or storage errors can still leave
preparation partial or prevent checkout registration.

[Codex-to-Copilot handoff measurements](../benchmarks/local-index/client-journey/README.md)
