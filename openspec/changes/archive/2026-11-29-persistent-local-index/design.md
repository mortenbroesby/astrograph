## Decision sequence

Use SQLite transactions to publish derived records. Separate worktree membership from content identity and include parser, tokenizer and format versions in reuse decisions. Validate membership and content against the live checkout on search. Re-read selected source before emitting evidence. Keep scan mode available for comparison and recovery. Start with TS-family declaration extraction through the current grammar dispatch. Keep persistence independent of a particular language, client or repository layout.

## Adoption criteria frozen before candidate measurements

Use the existing Nemlig and Zustand revisions, the same release build profile, resource budgets, host and query order. Use fresh disposable roots and cache directories per trial, then reuse both across processes inside each trial. Alternate baseline and candidate, with at least five paired trials per corpus. Report raw samples, medians, cache bytes and unavailable counters. OS filesystem caches are uncontrolled.

Require exact scan parity for ordered results, bytes, coordinates and source coverage. Require zero unchanged declaration reparses on a fresh-process hit and isolated dirty worktrees. For default rollout require lower median fresh-process elapsed time on both corpora and lower median total elapsed time across the benchmark journey on both. Retain opt-in if the evidence is mixed. Fall back to scanning on cache failure. Any stale citation or cross-worktree leak blocks rollout. Judge agent tokens only in real client runs at matched quality. Evaluate local embeddings only after independently labeled vocabulary-gap misses.

## Declaration prototype

The opt-in SQLite database stores content-addressed declaration spans and parse coverage. A live traversal establishes checkout membership for each request, so the database needs no checkout path or source snapshot. BLAKE3 keys include the exact file bytes, grammar selection, extractor code and locked dependency versions. A record checksum detects accidental payload substitution. An incompatible table, failed read or mismatched checksum causes extraction from live source. Writes are independent atomic SQLite statements. Lock contention falls back to extraction with no waiting. No daemon is required.

Rusqlite supplies safe SQLite bindings under MIT and uses its bundled SQLite feature for consistent installation on laptops. BLAKE3 supplies a portable content digest and Serde derives encode the internal record. Cargo locks dependencies for Rust 1.90. The cache directory must already exist outside the selected checkout. Measurements and additional concurrency and recovery trials gate default rollout.

## First answer and lazy population

The first lexical answer must be available before population of a missing index. Run the existing search on misses and send its response through stdio before scheduling derived-data writes. Limit pending work by bytes and concurrency. Reuse successfully committed records from partial builds. An interrupted or unavailable worker can affect later latency but must never affect search coverage, ranking or citations. Benchmark cold response separately from process shutdown, background completion and immediate follow-up requests. Compare first-answer latency against a fresh scan before deciding rollout. The synchronous declaration prototype from #205 remains a separate baseline for migration to the same response-first behavior.
