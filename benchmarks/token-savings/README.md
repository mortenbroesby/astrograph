# How many tokens does a targeted lookup return?

Run from the repository root with Rust and Python. The benchmark dependency is confined to the measurement process.

```sh
cargo build --locked --release
uv run --no-project --with tiktoken==0.14.0 python -B benchmarks/token-savings/measure.py target/release/astrograph
```

The [baseline](baseline.json) used source revision `5d697b79`. The script verifies the two existing corpus file hashes and the byte ranges containing the required evidence. It counts each model-visible text result once using both cl100k_base and o200k_base. A positive delta means Astrograph returned fewer tokens. Retain negative deltas. Binary hashes can differ across builds.

Both workflows receive human-selected search terms. Astrograph receives the declaration name. The targeted shell workflow uses the existing grep and bounded sed plan. Whole-file reading is a secondary comparison. These trials measure the cost of returning evidence for known locations. Behavior discovery, agent decisions, tool schemas, request arguments and repeated provider input belong in the paired client trials. Model-visible MCP text and raw serialized wire bytes are different measurements. The [compact-output experiment](../../openspec/changes/compact-search-results/design.md) holds hit records constant to isolate encoding cost.

## Why these counters

The earlier TypeScript implementation used tiktoken with cl100k_base for exact counts and tokenx for approximate counts. Its seven-case trial found 17.75% mean absolute percentage error and 41.18% worst-case error for tokenx. Both gpt-tokenizer and js-tiktoken agreed on all seven cases. The project kept tiktoken after considering latency, memory and package size. Using the same vocabulary gives us a historical reference. Counting the actual returned text is inexpensive in an offline benchmark. [Original tokenizer study](https://github.com/mortenbroesby/astrograph/blob/2da8774/docs/reviews/tokenizer-estimator-research-2026-07-22.md)

JCodeMunch calibrates language-specific estimates on deterministic chunks of pinned repositories. Its scripts count the same chunks locally with cl100k and through Anthropic's counting endpoint, subtract request overhead, and publish language ratios when at least two repositories support them. Another script checks 15 lookups against the whole-file alternative and counts the responses served. That calibration answers a provider-estimation question. For Astrograph's Codex workflow we can measure tool output offline and record provider-reported usage separately when available. [Calibration and lookup scripts](https://github.com/jgravelle/jcodemunch-mcp/tree/42935709115e8b74b0b5f33164360785912c79e4/benchmarks/savings_tokenizer)

| Known lookup | Whole-file tokens | Targeted shell tokens | Astrograph JSON tokens |
| --- | ---: | ---: | ---: |
| Unit price | 31 | 32 | 48 |
| Integrity digest | 308 | 25 | 131 |

These are cl100k_base counts. On the digest lookup the source declaration costs 177 fewer tokens than the whole file and 106 more than the targeted shell output. The shell plan has the answer's line range in advance. This small comparison establishes a measurable baseline for the next encoding and discovery trials.
