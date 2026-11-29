# Repeated Astrograph retrieval on an Intel Mac

Does an immediate identical search do less work than another prime followed by the same target? The study holds the second query fixed within each pair, runs Astrograph release `0959554b` on pinned Zustand, and uses the original declaration-mode search and unchanged line/byte fingerprints. The eight primary pairs and two separate diagnostic pairs were [frozen before collection](https://github.com/mortenbroesby/astrograph/commit/c4da52275ec6a1e7ec78c0536d93afb13a738a6e). Each target appears four times in each primary condition with balanced order. See the [protocol](protocol.json) for the schedule, case, units and cache boundaries.

## Reproduction

From the repository root set `study=benchmarks/local-index/resource-trials/query-history`. The default replay requires the complete roster and uses Python’s standard library. A missing or stale source fingerprint invalidates a nominally fast result.

```sh
python3 "$study/study.py" replay
python3 "$study/study.py" replay "$study/initial-multipart-failure.json"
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
