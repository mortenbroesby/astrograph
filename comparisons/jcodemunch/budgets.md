# Area 4 · Context selection and response budgets

**Goal.** Can a developer cite the complete west implementation of
`quoteTotal`, and sometimes east too, under a fixed call and reply allowance?
A name, handle or plausible body from another file earns no credit.

**Decision.** Keep both routes. Ask for excerpts when one call matters.
Use selections when several irrelevant bodies are long and there is room
for the reads. Scope first if the paths are already known. The [R11 replay](#invisible-results)
records the subsequent eviction fix.

## Complete answers

Prepared MCP sessions, broad discovery, default Astrograph encoding.
Numbers are complete reply bytes in call order. Both repetitions agreed.
Direct takes one call. The other routes take two, or three for the pair.

| Original TypeScript case | Astrograph direct | Astrograph selections and reads | jCodeMunch search and verified reads |
| --- | ---: | ---: | ---: |
| Solo, one small file | 457 | 363 + 261 = 624 | 352 + 621 = 973 |
| Short, six small files | 1,963 | 1,479 + 261 = 1,740 | 1,468 + 621 = 2,089 |
| Wide, four long decoys | 8,843 | 1,495 + 261 = 1,756 | 1,472 + 621 = 2,093 |
| Pair, same files, two required bodies | 8,843 | 1,495 + 522 = 2,017 | 1,472 + 1,242 = 2,714 |
| Large, only west long | 3,683 | 1,483 + 1,145 = 2,628 | 1,469 + 1,564 = 3,033 |
| Held, nested paths and longer decoys | 13,487 | 1,563 + 266 = 1,829 | 1,536 + 636 = 2,172 |

### Verdict by limit

Each cell gives completed cases out of six at **one / two / three** allowed
calls. Apply the call ceiling and total bytes together. For each recorded
total B the route fits at B and fails at B − 1 given enough calls. These
are offline checks of captured replies. An overrun is a failed workflow
even when the last response contains the right source.

| Total bytes | Direct | Selections | jCodeMunch |
| ---: | --- | --- | --- |
| 2,048 | 2 / 2 / 2 | 0 / 4 / 5 | 0 / 1 / 1 |
| 4,096 | 3 / 3 / 3 | 0 / 5 / 6 | 0 / 5 / 6 |
| 8,192 | 3 / 3 / 3 | 0 / 5 / 6 | 0 / 5 / 6 |
| 16,384 | 6 / 6 / 6 | 0 / 5 / 6 | 0 / 5 / 6 |

With three calls, Astrograph selections and jCodeMunch search plus reads
reach citation parity from 4 KiB. Broad direct needs 16 KiB for all six.
At 2 KiB both products complete solo and neither completes large. Only
Astrograph completes short, wide, pair and held on these routes. The
reserved case confirms the wide prediction. A product-wide lead remains
unresolved. Other retrieval routes could change the result, and the
[selection lifetime control](#invisible-results) failed. These cases isolate
[C16](capabilities.md#c16) and [C17](capabilities.md#c17). The
[N4](scenarios.md#n4) binding question and joint context selection remain open.

### Challenge the route

Supplemental checks repeated twice, outside the primary scores.
Costs below are incremental. The single-path filters followed broad
retrieval in the same sessions. In a separate pair session the glob
followed the east and west requests. These figures do not establish
fresh-session costs. Add prior calls when replaying the whole sequence.

- **Known paths change the task.** Filter discovery to west using
  `include` or `file_pattern`. Direct versus comparator search plus source
  cost 457 versus 1,376 bytes for solo, short and wide, 2,177 versus 2,320
  for large and 467 versus 1,406 for held. For pair, Astrograph returned
  both exact bodies with `[ew]*.ts` in one call for 763 bytes, or two
  explicit calls for 914. Verify what the glob actually matched.
- **Encoding can reverse a recommendation.** With `format=auto`, direct
  short used 1,374 bytes, beating 1,740 even after decoding and checking
  every body. Large used 3,094 and pair stayed at 8,843. Batching both
  comparator identifiers cut pair to two calls and 2,593 bytes. This
  closes the two-call gap at 4 KiB and still exceeds 2 KiB.
- **A cheap first reply can strand the reader.** Large selections leave
  565 bytes at 2 KiB. The required read takes 1,145. The advertised
  `read_selected` has no separate byte ceiling. With independently known
  lines 2–10, `read_source` includes the final CRLF, bytes [7,859).
  It fits at 1,116 result bytes (1,151 wire). At 1,115, 512 and 320 it
  safely returns unresolved with truncation, no excerpt and suggested
  retry through line 9, 4 and 2 respectively (184 result, 219 wire).
  This does not complete the citation or verify a previous selection.

## Native search limits

Set `max_result_bytes` on Astrograph in fresh sessions. Count compact
UTF-8 JSON for the entire MCP result. The enclosing reply adds 35 bytes
for these single-digit IDs. Each row gives the unrestricted result N and
visible hits at each cap. Only a full row includes west, last in this
fixture. For selections a full row still needs every required read.

| Case and route | N bytes | At N | N−1 | 320 | 512 | 1,024 | 2,048 | 4,096 | 8,192 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Solo direct | 422 | 1 | 0 | 0 | 1 | 1 | 1 | 1 | 1 |
| Solo selections | 328 | 1 | 0 | 0 | 1 | 1 | 1 | 1 | 1 |
| Short direct | 1,928 | 6 | 5 | 0 | 0 | 2 | 6 | 6 | 6 |
| Short selections | 1,444 | 6 | 5 | 0 | 1 | 3 | 6 | 6 | 6 |
| Wide and pair direct | 8,808 | 6 | 5 | 0 | 0 | 0 | 0 | 1 | 3 |
| Wide and pair selections | 1,460 | 6 | 5 | 0 | 1 | 3 | 6 | 6 | 6 |
| Large direct | 3,648 | 6 | 5 | 0 | 0 | 2 | 5 | 6 | 6 |
| Large selections | 1,448 | 6 | 5 | 0 | 1 | 3 | 6 | 6 | 6 |
| Held direct | 13,452 | 6 | 5 | 0 | 0 | 0 | 0 | 1 | 2 |
| Held selections | 1,528 | 6 | 5 | 0 | 1 | 3 | 6 | 6 | 6 |

All 192 capped searches fit. Independent reconstruction with notices
found no longer fitting prefix. Every shortened list signalled budget
truncation. All 64 clipped direct replies also included `hits_omitted`
and `match_count`. The 44 clipped selection replies included neither.
Use the budget flag for both modes. Even complete source coverage can accompany zero visible
hits. At 1,459 for pair the reader can get east and still miss west.
Count that as incomplete. Narrow or increase the allowance and charge
the failed attempt too.

## Invisible results

In one unchanged short session obtain a west selection with a path
filter and read it. Run six broad selection searches capped at 320,
checking the original after each. No hits were visible. It worked through
five rounds, then returned stale without source. Six uncapped rounds
also evicted it. Six capped direct searches left it current.

Isolate one invisible match per request with an east filter at 320.
In both runs the west handle was current at checks 30 and 31 and stale
at 32. Fresh discovery and a new read recovered identical bytes.
Including the original search, 32 probes, three checks and recovery,
this cost 38 calls and 8,934 bytes (170/152 ms). Rediscovery and read
alone added 366 + 262 bytes after the 97-byte stale reply.
At the tested revision, [response construction](https://github.com/mortenbroesby/astrograph/blob/b9d36d9c024c733ea13b3a3b8b0e90d30190343b/src/response.rs)
called `remember` before trimming the suffix. The store evicted at 32.
The stale refusal was safe. The [contract at that revision](https://github.com/mortenbroesby/astrograph/blob/b9d36d9c024c733ea13b3a3b8b0e90d30190343b/openspec/specs/selected-source/spec.md)
guaranteed no minimum lifetime.

[R11 installed replay](../../openspec/changes/archive/2026-12-16-retain-visible-selections/tasks.md#merged-replay)
confirmed the fix on `d0613d95`. Only the last 32 returned handles count
toward [session retention](../../openspec/specs/selected-source/spec.md).
The timings and recovery costs above describe the original build.
See [R11–R13](../../engineering/backlog/174.md#context-roadmap).

## Repeat the investigation

Use [Area 1's installed Astrograph 2.4.0](indexing.md#repeat-the-check)
at b9d36d9c024c733ea13b3a3b8b0e90d30190343b (same product through #780),
[Area 3's isolated Python 3.13 environment](ranking.md#repeat-the-investigation)
and [jCodeMunch 1.108.543](https://pypi.org/project/jcodemunch-mcp/1.108.543/).
Use the [matching public guide](https://github.com/jgravelle/jcodemunch-mcp/blob/6c3fe3ec968368f079335d10307df2192c425738/USER_GUIDE.md#L700)
and public behavior only. Keep captures private. Original fixtures under
the repository licence, no third-party source or edits.

1. Commit only the generated files in a fresh Git root per repetition.
   In order, use a, b, c, d, east, west with extension `.ts` and indices
   0 through 5. Solo keeps only west with index 5. Held prefixes every
   path with `unit/`. Use UTF-8, no BOM and CRLF after every line.
   Generate each file with this Python expression using the index i and
   line count k. Set k to six for a through d on wide and pair, ten for
   those four on held, six for west on large and zero otherwise.

   ```python
   padding = ('  // quote "x" \\ 🚲 ' + 'x' * 110 + '\r\n') * k
   data = ('// ø\r\nfunction quoteTotal() {\r\n' + padding
           + f'  return "blå-{i}";\r\n}}\r\n').encode()
   ```

   SHA-256 prefixes of concatenated UTF-8 path, NUL and file bytes in
   order are solo `2c9ec7dd056ddc9e`, short `453beab99796e52b`,
   wide/pair `463b3c3240457cb8`, large `d73c3403bc37fe2e` and held
   `7a569bf7738f542c`.
2. Freeze labels before discovery. Require west, plus east for pair.
   Compare exact bytes from `function` through the closing brace, path,
   inclusive lines and any returned offsets. For k = 0, 6, 10 these are
   lines 2–4, 2–10, 2–14 and half-open byte ranges [7,53), [7,857),
   [7,1393). Independent review checked 12 histories and rejected 150
   mutations including wrong paths, clipped bodies, normalized newlines
   and shifted spans. Removing either required citation fails pair.
3. Run each case twice, reversing product order, held last without tuning.
   Deny network, isolate homes and caches, disable AI, enable comparator
   refresh on read. Initialize stdio MCP 2025-06-18 and check `tools/list`
   each time (15 Astrograph tools, six comparator controls including
   `order`). Prepare Astrograph with `prepare-index --root`, then serve
   each route in a fresh process. For jCodeMunch serve and index the
   folder with local identity in the same process as the query.
4. Search only for `quoteTotal`, limit ten. Use `search_code` in
   `declarations` or `selections` mode, then `read_selected` for each
   required handle in the latter case. Through `order` use JSON
   `search_symbols` then `get_symbol_source` with verification per
   required identifier. Read east first for pair. Allow 90 seconds.
   Sum all tool reply frames including envelope and final LF. Exclude
   requests and separately charged setup. No retries in primary runs.

### Setup and time receipts

Per prepared route add Astrograph preparation 112 bytes, initialization
153 and tool list 18,183. Comparator initialization 1,183 and list 4,700
are included with indexing below. Neither setup is free. The following
are summed observed request times in milliseconds rounded per repetition,
including waits. Astrograph setup uses the direct session for illustration.
CLI preparation took 38.1–86.8 ms. Initialization took 6.4–15.8 ms for
Astrograph and 780.6–2,528.2 ms for jCodeMunch, whose indexing took
120.6–274.4 ms. No latency, token, billing or agent outcome inference.

| Case | Comparator setup bytes | Astrograph setup ms | Comparator setup ms | Direct ms | Selections ms | Comparator ms |
| --- | --- | --- | --- | --- | --- | --- |
| Solo | 7117/7116 | 104/49 | 2303/1052 | 40/28 | 41/30 | 932/1074 |
| Short | 7165/7165 | 52/49 | 1335/1889 | 26/28 | 36/30 | 2330/868 |
| Wide | 7165/7164 | 50/54 | 1153/1050 | 41/28 | 27/32 | 1030/892 |
| Pair | 7165/7165 | 82/83 | 2786/2039 | 36/49 | 43/58 | 1728/1689 |
| Large | 7164/7164 | 50/52 | 987/1002 | 30/27 | 31/26 | 758/772 |
| Held | 7195/7194 | 46/49 | 938/906 | 25/27 | 32/32 | 744/754 |
