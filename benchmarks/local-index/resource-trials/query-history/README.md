# Repeated Astrograph retrieval on an Intel Mac

Does an immediate identical search do less work than another prime followed by the same target? The study holds the second query fixed within each pair, runs Astrograph release `0959554b` on pinned Zustand, and uses the original declaration-mode search and unchanged line/byte fingerprints. The eight primary pairs and two separate diagnostic pairs were [frozen before collection](https://github.com/mortenbroesby/astrograph/commit/c4da52275ec6a1e7ec78c0536d93afb13a738a6e). Each target appears four times in each primary condition with balanced order. See the [protocol](protocol.json) for the schedule, case, units and cache boundaries.

## Measured results

All 64 primary responses and all 16 separate diagnostic responses matched the unchanged ordered source/freshness fingerprints, including each partial-coverage notice. Identical immediate searches repeated foreground declaration parsing. In the diagnostic matched pairs, the immediate repeat parsed 12 of 33 files for useShallow and 19 of 33 for shallow. The changed-prime counterparts parsed 15 and 17 respectively. All four diagnostic cold searches parsed 33. All four restart searches parsed zero and reused 33. All four post-edit searches parsed one and reused 32 while returning fresh source.

| Target | Prime history | Cold median ms | Immediate median ms | Restart median ms | Post-edit median ms |
| --- | --- | ---: | ---: | ---: | ---: |
| useShallow | Identical | 720.4 | 989.4 | 106.3 | 51.0 |
| useShallow | Different | 948.2 | 706.7 | 59.8 | 41.8 |
| shallow | Identical | 1,070.9 | 1,543.1 | 74.0 | 34.3 |
| shallow | Different | 901.2 | 1,046.0 | 51.7 | 22.9 |

Each cell is a median of four absolute observations through source grading. The immediate differences paired by slot (changed minus repeat) had medians of −190.4 ms for useShallow (range −717.8 to +307.1) and +5.4 ms for shallow (range −659.9 to +775.4). Both ranges cross zero. These runs establish repeated parse work and do not establish a consistent repeat-query speed advantage. The record contains absolute wait4 CPU/RSS, page faults and scheduler counters for both processes. Across the four target/history groups, median cold-process peak RSS was 10.30–10.90 MiB, versus 4.49–5.10 MiB after restart.

Observed portable token counts for evidence alone were 119 for useShallow, 260 for shallow and 120 for the edited useShalloZ. Each response also emitted a 14-token partial-coverage notice, giving respective sums of 133, 274 and 134 across the two text parts. There were no agent answers or provider counters.

A measurable next hypothesis is that background cache population races the immediate query. These foreground counters do not identify the cause. A separate experiment could synchronize or observe cache publication and compare the same frozen pairs while holding source quality fixed.

The [independent primary-1 repeat](independent-primary-1.json) reproduced all eight source/freshness grades. Its immediate repeat/changed receipt times were 483.149/654.595 ms. This extra pair is excluded from the main results. The reviewer independently rejected missing and reversed slots and an artificially faster stale post-edit result. [Published findings](https://github.com/mortenbroesby/astrograph/issues/238#issuecomment-7258412930).

## Reproduction

From the repository root set `study=benchmarks/local-index/resource-trials/query-history`. The default replay requires the complete roster and uses Python’s standard library. A missing or stale source fingerprint invalidates a nominally fast result.

```sh
python3 "$study/study.py" replay
python3 "$study/study.py" replay "$study/initial-multipart-failure.json"
python3 "$study/study.py" replay "$study/independent-primary-1.json" --pair primary-1
python3 -m unittest tests.test_query_history
```

For independent native capture, use the x86_64 macOS release with the SHA-256 from the [prior reproducible build](../builds.json) and a Git repository containing the frozen Zustand commit/tree. The driver exports the commit into a fresh private corpus for each journey. The output must be a new file. The optional `--pair primary-1` on **both** collect and replay selects a separately labelled two-journey verification.

```sh
python3 "$study/study.py" collect --binary /path/to/astrograph --repository /path/to/zustand --output /tmp/query-history-new.json
"$token_python" "$study/study.py" tokenize /tmp/query-history-new.json
"$token_python" "$study/study.py" verify-tokens /tmp/query-history-new.json
python3 "$study/study.py" replay /tmp/query-history-new.json
```

Set `token_python` to the path of a Python interpreter with tiktoken 0.14.0 and the public o200k_base encoding cached. Tokenization and content hashing occur outside native query timing. `contents` stores each distinct exact text once. The primary hash identifies MCP search evidence in content[0].text. Additional hashes preserve each subsequent user-visible coverage or truncation notice in order. Portable per-part counts exclude JSON wrapper/request/schema, provider usage, agent messages and billing. Running `verify-tokens` authenticates recorded counts using the original pinned tokenizer.

## Reading the records

`cold` starts a new process and application cache. `different` is the historical runner field name for the immediate second response, including identical queries. `restart` starts a new process with the same cache, requests the target again and uses its appropriate original A or B fingerprint. `edit` preserves size and mtime while changing the source and requests useShalloZ under the original freshness fingerprint.

All recorded times are seconds. The stage clock for cold and restart begins before process spawn, and for the immediate and edited query begins just before sending. `request_seconds` starts immediately before the response call in all four cases. `seconds` stops at complete stdout receipt. `graded_seconds` continues through the original source-byte and ordered fingerprint checks. Preparation, process shutdown, and private cache size are retained separately. Whole-process wait4 CPU seconds, RSS bytes, switches and page faults cover two queries plus server startup, background work and shutdown. They cannot attribute CPU or memory to one search.

Only the separate diagnostic pairs enable the release's existing ASTROGRAPH_INDEX_STATS. A single exact stderr line between the request and returned response can identify foreground declarations parsed and reused. Missing or ambiguous diagnostics remain unknown. This counter does not measure file reads, hash bytes or OS cache hits. Product src/declarations.rs reads source and computes the cache key before deciding whether to reuse declarations. Background cache progress and desktop load may vary. Timings here describe local observations and never gate CI.

The [initial attempt](initial-multipart-failure.json) retained all 20 journeys and their cold receipt/failure boundaries. The new adapter incorrectly assumed a successful response contained only one text item. The release appends user-visible coverage and truncation notices while the original grader checks the first evidence block. A native-shaped multiple-text regression and separate A/B native functional smoke confirmed the correction before the fixed-roster rerun.
