# Should a prepared session refresh after every save?

**Keep the prepared session open.** On these two declaration lookups, a second explicit preparation after the edit made the first answer slower in all twelve pairs. It never paid back within eight further requests. Starting from scratch, live lookup was fastest for a single edit and answer. Preparing once paid back for repeated queries.

## Evidence

Medians in milliseconds on the integrated [#788 release](https://github.com/mortenbroesby/astrograph/commit/a99216793099e31894af592a78bd029a0e4f5b3f). Each row has six trials per route. The first column of times starts at the save, including any refresh. The next three include startup, any initial preparation, original lookup and all requests through the indicated edited answer. The last also includes shutdown.

| Project and route | Since save, first | Total, first | +4 queries | +8 queries | With exit |
|---|---:|---:|---:|---:|---:|
| Frontend Lab live | 260 | 578 | 1,640 | 2,691 | 2,693 |
| Prepare again | 165 | 1,186 | 1,396 | 1,603 | 1,605 |
| Prepare once | 52 | 1,091 | 1,296 | 1,501 | 1,502 |
| eShop live | 336 | 730 | 2,069 | 3,438 | 3,442 |
| Prepare again | 255 | 1,715 | 2,083 | 2,446 | 2,451 |
| Prepare once | 101 | 1,568 | 1,936 | 2,304 | 2,309 |

The first sampled sustained benefit for preparing once versus live was **four additional questions on Frontend Lab and eight on eShop**. On eShop the four-query saving was only 6.5% paired. These are intervals between sampled checkpoints, not exact crossover counts. Require paired median savings of at least 15% and 20 ms, with five of six wins at that checkpoint and every later one including exit. Preparing again must beat both other routes with setup included. It beat live at the same sampled checkpoints but never beat continuing the session.

All 396 timed lookups returned the labelled bytes, including 36 sibling checks. Coverage was always partial. The declaration store left six files unprepared on Frontend Lab and two on eShop. Each active session made one original and nine edited calls. Requests and replies were 161 and 867 bytes on Frontend Lab, 164 and 1,488 on eShop. Initialization added 237 sent and 153 received. Each preparation returned 112 bytes. No client retries or timeouts. Largest observed process RSS was below 26 MiB and the largest final store below 0.5 MiB. No compiler or SCIP preparation is included.

## What repeated?

All 66 responses in a separate instrumented round matched the release's full lookup results. Counts below include the foreground lookup and any explicit refresh through the first correct edited answer. The content keys count declaration source digests. Source bytes include the final hit reread.

| Project and route | Source bytes | Content keys | Registered parser calls |
|---|---:|---:|---:|
| Frontend Lab live | 773,509 | 0 | 334 |
| Prepare again | 1,545,963 | 668 | 1 |
| Prepare once | 773,509 | 334 | 1 |
| eShop live | 1,012,733 | 0 | 567 |
| Prepare again | 2,004,614 | 1,134 | 1 |
| Prepare once | 1,012,733 | 567 | 1 |

Without another preparation, the initial edited request hit 333 or 566 records. Background publication added one digest per project after the response. No explicit writer lock sleeps were observed. Instrument successful source reads in `search::read_source`, declaration keys in `index::Index::declaration_key`, parser calls in `declarations/registered.rs` and lock retries in `index::declaration_writer`. Separate request number and warmup thread. Match unchanged inputs by content hash. Time the unmodified binary only.

**Decision for [R4 and R5](../../engineering/backlog/174.md#retrieval-roadmap).** Existing declaration reuse removes most parses. Refreshing after each save duplicates reads and hashing. Keep current validation and skip an automatic full refresh. This comparison does not isolate a material cost for any single remaining step. Leave shared storage expansion gated. Relationship extraction, binding, a held-out checkout and a daemon require separate trials.

## Repeat the comparison

Use Rust 1.90.0, `cargo build --release --locked` on Intel macOS 13.7.8, Python 3.14.4. Release SHA-256 `c2b3a6dfecf5f6e615c103bc27cde30c18fc2305d54bfc65afa9551f99077098`. Keep source and raw responses private.

- Verify the full [Frontend Lab export](../frontend-lab/README.md) at `1f7ac856af8054cdc1fedd9a9d54637fb2415771`. In `gallery/demo-kit/focus.ts`, change the positive step in slideDelta from 1 to 2. Require lines 25–29 and bytes [865,1054).
- Extract the MIT [eShop archive](https://github.com/dotnet/eShop/tree/f75cb1d7f56b6a65dbe0eb578a3e8317a542d6bd) with SHA-256 `e3d00773c86380bfcaf5175f171f82e4538a7603f2cc44402f1529ef98e53d54`. Rename the local items to found at definition and use in CatalogApi.GetItemsByIds in `src/Catalog.API/Apis/CatalogApi.cs`. Require lines 207–214 and bytes [9577,10027), including the attribute. An excluded instrumentation pilot caught the omitted attribute. Retain the independent method-only check at [9681,10027) too.
- Commit each full tree and add a detached sibling. Start each route from original bytes with a fresh private home and store. L disables caching, P prepares before startup and after saving, S prepares only before startup. Use all six orders LPS, PSL, SLP, SPL, PLS, LSP, alternating project order starting with Frontend Lab. Run sequentially. OS page cache is uncontrolled.
- Initialize one stdio MCP session per route and request `search_code` in declarations mode by exact name with limit five. Preserve file size and restore nanosecond mtime on save. Check the original, first edited answer and 1, 2, 4 and 8 additional identical queries. Check every intervening reply too. Then open the untouched sibling with the same cache. Require one hit with the labelled path, lines, byte range and live excerpt. Reject the old excerpt at all 324 edited positions. Require equal results across routes including coverage.
- Sum elapsed operation times, excluding fixture writes, grading and the separate sibling check. Reject operations over 30 seconds, peak process RSS over 1 GiB or a final store over 1 GiB. Store size was checked after shutdown, so peak disk usage is unknown. Repeated identical lookups favor reuse. Reopen this decision if a different edit mix or measured relationship workload reverses the margin.
