# Matched JCodeMunch lookup benchmark

This replay uses the [JCodeMunch 1.108.473 benchmark publication](https://github.com/jgravelle/jcodemunch-mcp/tree/dbaf2df562c866248f80ba4bd03377e89130f78f/benchmarks), its exact five query strings, and all three pinned repositories. Both tools receive the same input without path or language hints. The Astrograph binary was built from `12a92b6b0cf3200ec2e347b8e45d51f1907086b0`.

| Fixture | Git commit | License |
| --- | --- | --- |
| [Express](https://github.com/expressjs/express/tree/1faf228935aa0a13111f92c28ee795be64ce3f0f) | `1faf228935aa0a13111f92c28ee795be64ce3f0f` | [MIT](https://github.com/expressjs/express/blob/1faf228935aa0a13111f92c28ee795be64ce3f0f/LICENSE) |
| [FastAPI](https://github.com/fastapi/fastapi/tree/a64dfbbd21a445288ff583d58e1f646fe6baf3af) | `a64dfbbd21a445288ff583d58e1f646fe6baf3af` | [MIT](https://github.com/fastapi/fastapi/blob/a64dfbbd21a445288ff583d58e1f646fe6baf3af/LICENSE) |
| [Gin](https://github.com/gin-gonic/gin/tree/75ccf94d605a05fe24817fc2f166f6f2959d5cea) | `75ccf94d605a05fe24817fc2f166f6f2959d5cea` | [MIT](https://github.com/gin-gonic/gin/blob/75ccf94d605a05fe24817fc2f166f6f2959d5cea/LICENSE) |

## Results

| Repository | Published grep + three whole files | JCodeMunch live | Astrograph three excerpts | Anchor matches, JCodeMunch / Astrograph |
| --- | ---: | ---: | ---: | ---: |
| Express | 75,202 | 3,716 | 1,798 | 1/5 · 2/5 |
| FastAPI | 433,567 | 8,601 | 1,566 | 2/5 · 0/5 |
| Gin | 161,263 | 4,399 | 2,261 | 2/5 · 2/5 |
| All 15 | 670,032 | 16,716 | 5,625 | 5/15 · 4/15 |

With five results, Astrograph used 9,837 tokens with JSON or 9,556 with auto encoding. Both returned the same passages and still matched 4/15 lookups. The three lookups where both tools matched an anchor used 2,276 JCodeMunch tokens and 1,072 Astrograph tokens. The tools could match different acceptable spans within the same lookup.

The initial replay included 378 extra tokens across the first FastAPI and Gin search responses. The next run matched the published count on every row. The replay now primes each isolated index once outside the measured corpus, with a fresh MCP process for each scored lookup. Two fetched FastAPI bodies failed the contiguous-source check and earned no evidence credit. The [per-query results](results.json) record those cases and the matched ranges.

**Decision.** Keep these 15 cases as the shared payload comparison. Use the evidence misses to guide ranking and source extraction before changing the default encoding. In particular, Astrograph returned FastAPI tests and documentation examples for several queries and recovered none of the preselected FastAPI spans. The two tools' token totals span different evidence coverage. A cost-per-answered-question comparison needs broader independently graded answers.

The [implementation lookup follow-up](implementation-lookup.md) replays these same cases on newer revisions and includes an independently labeled TypeScript transfer check.

## What is counted

- Published grep-and-read counts come from the pinned release result table. The denominator is the same in both comparisons. It includes a path list and three whole files.
- JCodeMunch searches for five symbols, then asks for the first three source bodies. The live replay uses the public MCP interface with auto encoding, fresh sessions per lookup, AI summaries disabled, and isolated indexes. The indexed-file and symbol counts must match the publication.
- Each Astrograph variant makes one public lexical search per query. JSON with three results matches the number of expanded hits. The five-result JSON and auto variants show the broader native workflow. Every JSON result is verified against the source bytes and line ranges.
- The tokenizer is `tiktoken==0.14.0`, `cl100k_base`. Each MCP text item is tokenized once. Client instructions, tool schemas, model reasoning, retries, and final answers are outside this lookup measurement.
- [Evidence anchors](anchors.json) were written from the pinned framework source before the first full replay. A lookup matches when it returns at least one of the listed core implementation spans in source-exact form. The anchors sample route registration and dispatch, middleware wiring, error handling, request and response types, and parameter binding. The broad published queries can admit other relevant evidence. This diagnostic reaches no verdict on complete answer quality.

## Reproduce

From the repository root, populate a scratch path with the three clean, LF checkouts using the [published checkout commands](https://github.com/jgravelle/jcodemunch-mcp/blob/dbaf2df562c866248f80ba4bd03377e89130f78f/benchmarks/REPRODUCING.md). Use directories named `express`, `fastapi`, and `gin`.

```sh
cargo build --locked --release
scratch=/absolute/path/to/bench-corpus
upstream=dbaf2df562c866248f80ba4bd03377e89130f78f
for name in tasks.json results.md jcm_reference.json; do
  curl -fsSLo "$scratch/$name" "https://raw.githubusercontent.com/jgravelle/jcodemunch-mcp/$upstream/benchmarks/$name"
done
uv venv --python 3.12 "$scratch/.venv"
uv pip install --python "$scratch/.venv/bin/python" jcodemunch-mcp==1.108.473 tiktoken==0.14.0
for repo in express fastapi gin; do
  env CODE_INDEX_PATH="$scratch/index-$repo" JCODEMUNCH_SHARE_SAVINGS=0 JCODEMUNCH_MAX_FOLDER_FILES=2000 \
    "$scratch/.venv/bin/jcodemunch-mcp" index "$scratch/$repo" --identity-mode git --no-ai-summaries \
    > "$scratch/index-$repo.json"
done
"$scratch/.venv/bin/python" -B benchmarks/jcodemunch-matched/probe.py \
  "$scratch" target/release/astrograph > "$scratch/astrograph.json"
"$scratch/.venv/bin/python" -B benchmarks/jcodemunch-matched/live-jcm.py \
  "$scratch" "$scratch/.venv/bin/jcodemunch-mcp" "$scratch/astrograph.json" > "$scratch/matched.json"
```

The checkouts, tool install, indexes and upstream artifacts stay in the scratch path. The committed results contain token counts, paths, coordinates, and verification statuses.
