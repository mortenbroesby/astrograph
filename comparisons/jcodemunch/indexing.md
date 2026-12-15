# Area 1 · Indexing and invalidation

**Goal.** After a developer saves a change, find the least work among the
tested routes that returns the current method from the right checkout.
The unchanged linked checkout must still return its original method.

**Decision.** Keep Astrograph's live checks. For this short declaration,
use `astrograph search MeasureParcel --mode declarations --root "$checkout"`
and select the labelled path and span. It supplied the edited bytes in one
call in all four direct trials. For an existing MCP session, discover again
and open the new selection. No manual index refresh was needed. If using
jCodeMunch and the edited file is known, explicitly refresh that file before
searching. Verify the answer against the checkout.

[Measured attempts](indexing-attempts.md) · [Capability C04](capabilities.md#c04) · [Reusable investigation template](../investigation-template.md)

## What changed since the previous study?

The [1.108.501 pilot](../../benchmarks/comparators/parcel-refresh.md) tested
restart **after** incremental indexing. It left waiting, restart alone and
single-file refresh open. We predicted that fresh discovery would recover a
same-size edit immediately, even with its timestamp restored. Returning the
original body would refute that prediction.

On 15 December 2026 we ran installed Astrograph 2.4.0 from
[`b9d36d9c`](https://github.com/mortenbroesby/astrograph/commit/b9d36d9c024c733ea13b3a3b8b0e90d30190343b)
(the tree integrated by #775) against installed jCodeMunch MCP
[1.108.542](https://pypi.org/project/jcodemunch-mcp/1.108.542/).
The publisher's [refresh settings](https://github.com/jgravelle/jcodemunch-mcp/blob/5e98247f584d8dde9b2225f9ed1c5ae7f76d0b69/CONFIGURATION.md)
motivated the 31-second wait. The [single-file operation](https://github.com/jgravelle/jcodemunch-mcp/blob/5e98247f584d8dde9b2225f9ed1c5ae7f76d0b69/USER_GUIDE.md#L680)
motivated a separate follow-up. Neither document establishes what happened
in a particular run.

## Which route returned current bytes?

Each cell counts exact answers in two independent histories. Each row starts
again from prepared state. Reading down the table is **not** a recovery sequence.

| First action after the edit | Astrograph changed time | Astrograph restored time | jCodeMunch changed time | jCodeMunch restored time |
| --- | --- | --- | --- | --- |
| Discover and read immediately | 2/2 | 2/2 | 0/2 | 0/2 |
| Wait 31 seconds, then read | 2/2 | 2/2 | 2/2 | 0/2 |
| Restart alone, then read | 2/2 | 2/2 | 2/2 | 0/2 |
| Incremental preparation, then read | 2/2 | 2/2 | 2/2 | 0/2 |
| Incremental preparation, restart and read | 2/2 | 2/2 | 2/2 | 0/2 |
| Rebuild first, then read | 2/2 | 2/2 | 2/2 | 2/2 |
| Separate follow-up · direct CLI search or targeted file refresh plus read | 2/2 | 2/2 | 2/2 | 2/2 |

**Observation.** Astrograph has a current-source advantage on immediate
discovery in this fixture. On a reserved variant, Astrograph returned 4/4
current methods and jCodeMunch returned 4/4 old bodies. A stale body could
carry a fresh label. The evidence cannot identify the internal cause.

**Developer outcome.** Both tools could finish within budget when recovery
was allowed. All 16 stale answers recovered after an explicit full reindex
and retry. For a restored-time immediate miss, that path cost five calls
and 5,424 reply bytes including the failed pair. Refreshing the known file
first took three calls and 2,458 bytes in each follow-up. Those were fresh
trials. We did not measure a targeted retry after an initial miss.

**Trade-off.** Astrograph's two-call warm pair used 1,433 reply bytes against
2,273 for jCodeMunch. On a prepared process restart the totals were 19,769
and 7,618 bytes respectively. Tool listing alone used 18,183 and 4,700 bytes.
The one-call CLI response was 715 bytes. These figures describe distinct
routes. They do not measure billed tokens, agent success or speed superiority.

## What could fool us?

- In 38 paired histories per tool, every original, unchanged, reopened and
  sibling check returned the original method. The sibling was first queried
  after the edit. The two checkouts shared isolated cache storage but used
  distinct checkout identities. Astrograph used a separate root and
  jCodeMunch returned a distinct repository ID. This tests isolation on
  opening the sibling. Concurrent writers remain untested.
- After incremental refresh, both tools found the moved method twice and
  omitted the deleted path twice while retaining the C# control. A bounded
  search alone cannot prove global absence.
- With a broken trailing class, Astrograph reported partial coverage and
  omitted the target twice. jCodeMunch returned the exact earlier method
  twice. That is useful local evidence and gives no assurance of whole-file
  validity. Keep this difference visible. Never treat partial coverage as
  a proven miss.
- Independent replay checked all 38 paired histories, including discovery
  identity, reply sizes and recovery totals. It rejected 60 stale substitutions
  and 76 wrong-checkout substitutions. A preliminary recorder required an
  explicit parent on TypeScript selections. We corrected it to verify the
  independently labelled owner and span. Both setup pilots were excluded.
  The comparison assumes the caller knows which occurrence to open.
  It does not measure automatic disambiguation or reuse of old handles.

## Roadmap

| Horizon and owner | Next action | Finish or stop |
| --- | --- | --- |
| Short · retrieval maintainers | Keep the current read path. Use the direct command above when the excerpt fits. Add a public regression for restored timestamps with an unchanged linked checkout and a same-name decoy. | Require exact current bytes, correct owner, unchanged sibling and explicit partial coverage on invalid syntax. Reopen live verification on any stale answer. |
| Medium · benchmark maintainers | Repeat the direct and selected routes on the existing Frontend Lab and .NET stories. Charge preparation, schema, changed-file reads and every retry. Separate compiler preparation. | Freeze limits first. Identify the first repeated operation whose removal improves total work at equal evidence. If no such operation survives both stories, retain current preparation. |
| Long · index maintainers, conditional on medium results | If repeated work dominates, trial bounded reuse in the existing content-keyed store. Coordinate with [indexed relationships](../../openspec/changes/index-verified-relationships/design.md) before extending storage. | Require held-out benefit, current-source verification, checkout isolation, interruption, upgrade and rollback controls, independent review and installed replay. Drop the change on regression. |

The short-term regression is the next delivery. These results alone justify
neither a watcher nor a new cache format. The [prior lookup decision](../../openspec/changes/archive/2026-12-15-consolidate-tree-sitter-analysis/comparison.md#current-source-qualification-for-746)
still applies. Fewer parses did not guarantee acceptable edited latency.

## Repeat the check

1. Build with locked dependencies from the pinned tree and install into an
   empty prefix. The Intel macOS binary SHA-256 was
   `7d9eced43ec662cce2542edf3f5a4fdb05676a5bbd0a6cc3aefd68f994801e30`.
   Use a separate Python 3.13 environment for the pinned comparator. Follow
   the [Parcel setup](../../benchmarks/comparators/parcel-refresh.md#repeat-the-observation)
   for each fresh run. Use an empty home, isolated caches, no provider
   credentials, network denial, AI summaries off and refresh on read enabled.
   Check the effective configuration. At each startup initialize MCP
   2025-06-18 and list tools. We saw 15 Astrograph tools and six comparator
   controls including `order`. Keep raw frames private.
2. Commit the four [original fixtures](../../openspec/changes/archive/2026-12-15-consolidate-tree-sitter-analysis/comparison.md)
   and create a detached linked worktree at that commit. Freeze
   `Parcel.ts`, Envelope, lines 3–5, UTF-8 bytes [37,87), including internal
   CRLF. Exclude Crate and C# namesakes. The [offline check](../../benchmarks/comparators/parcel-refresh.md#run-the-offline-check)
   supplies the hashes. On the reserved variant rename the file to Ticket.ts
   and replace Envelope with Dispatch and blå with råt before committing.
   Edit råt to sød at the same offsets. Run this variant only for immediate
   reads under both timestamp conditions after the primary series.
3. For each condition run twice, reversing tool order. Prepare Astrograph
   with `prepare-index` and use `search_code` in selections mode followed by
   `read_selected`. For jCodeMunch use local `index_folder`, `search_symbols`
   and verified `get_symbol_source` through the advertised dispatcher. Search
   for MeasureParcel with limit five. Require a unique labelled path and
   start line, the expected owner from identity or independently checked
   range, exact lines and exact bytes. Repeat discovery and read in the
   running process, then a new process with the same cache.
4. Edit only the active TypeScript file as in Parcel. Check size and
   nanosecond mtime. Apply one table row, then repeat discovery and read.
   Use default incremental indexing for ordinary preparation. Full means
   a fresh Astrograph cache and process or comparator indexing with
   incremental disabled. After a stale answer rebuild and retry once.
   Separately test a move to Moved.ts, deletion and appending
   `class Broken {` followed by CRLF, each with incremental refresh.
   In the follow-up use direct Astrograph search or comparator `index_file`
   on the edited absolute path before discovery. Finally prepare and read
   the sibling. Require its original bytes.
5. Stop each action at the first correct answer or eight public calls,
   256 KiB complete replies or 90 seconds. Correctness comes first, then
   public calls. Count CLI invocations and MCP tool calls. Include process
   startup, initialization and tool discovery in elapsed time and response
   bytes where incurred. Sum serialized stdout including newlines. Charge
   waits and failed attempts. Read setup separately in the [attempt table](indexing-attempts.md).
   The batch ran up to four histories concurrently with separate follow-ups.
   No latency advantage was tested.
