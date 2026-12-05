# BM25 passage ranking on pinned code

Astrograph's shipped scorer combines term-frequency BM25 with path terms, a path-role penalty and exact-expression or definition priorities. The definition rule can also change the returned excerpt window. This study compares ranking changes on the [published matched suite](../README.md) and its three previously labelled [Zustand transfer questions](../heldout-zustand.json). Source revision `47212da589dff8f368ebb08dd3013e77576fe31b` has the same `src`, Cargo manifest and lockfile as product merge `46fb379146bf1decc236ecd95daf3fabfe18502f`, the unmodified reference build.

| Primary suite, 15 questions | Exact anchor @3 | Exact anchor @5 | Mean reciprocal rank @5 | Total top-five tokens | Median call ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shipped, initial run | 6 | 6 | .356 | 9,236 | 33.29 |
| Body BM25 | 4 | 4 | .233 | 9,413 | 33.84 |
| Body + path BM25F-style | 4 | 4 | .189 | 9,664 | 34.63 |
| Shipped, follow-up run | 6 | 6 | .356 | 9,236 | 34.67 |
| Body BM25 with shipped priorities and windows | 6 | 6 | .356 | 9,217 | 34.67 |
| Body + path with shipped priorities and windows | 5 | 6 | .313 | 9,185 | 34.14 |

On the initial run, the selected source span appeared in the first three results for 6/15 shipped queries, while an acceptable *file* appeared for 14/15. Eight of nine failed questions already reached an acceptable file. Both simpler alternatives reached 8/15 acceptable files at depth three. Field weighting moved Gin’s request/response anchor from first to third relative to plain body BM25. For the frozen three-question Zustand set, every arm covered 2/3 at depth three and missed listener removal. The initial standalone alternatives placed the eager-listener anchor second; shipped and both follow-up variants placed it first.

The second study kept the shipped priorities and excerpt reconstruction and changed only term weighting. Body-only weighting then reproduced every shipped first-anchor rank. Field weighting pushed the Express route-handler anchor from third to fifth and Gin request/response from first to second. Keep the current ranking. These results favor testing passage selection within a retrieved file. They provide no information about comparative caller traversal or the effects of another tokenization scheme.

## What was measured

- All arms used the Rust server’s normal source discovery, tokenization, 12-line passage boundaries, one hit per file and public stdio interface. Each used a persistent process per repository with content caching disabled. The pinned checkout and Git cleanliness were verified before each group.
- Body BM25 counted repeated terms rather than term presence. It used the shipped whole-token and camel-component analyzer, unique query terms, `k1 = 1.2`, `b = 0.75` and `ln(1 + (N - df + 0.5)/(df + 0.5))`. The two-field treatment used body TF divided by its BM25 length normalizer, plus twice the raw path TF. It applied saturation once to that combined frequency and counted document frequency across either field. Path length normalization was zero. Weight and coefficients were fixed before measurement. The follow-up kept the same coefficients.
- The initial study disabled path-role penalties, exact-expression priority and definition priority/window selection on both experimental arms. The follow-up, designed after reading the initial results, restored those behaviors together. It cannot isolate the effect of each priority. The historical comparator lookup result of 5/15 at depth three came from [PR #442](../implementation-lookup.md); the new arms were scored against the labels.
- Three rounds rotated the order of the three arms per query. All attempts, including misses, contribute to the timing summary. Every returned byte range was checked against the checkout and all three repetitions had identical ranked hit coordinates and response size. The source-free [initial](initial.json) and [follow-up](ablation.json) rows keep per-query ranks, hit paths/ranges, per-arm binary digest, content tokens, serialized bytes and all three call times. The independent Python scalar scorer also checked every matching synthetic passage against Rust (52/53 body and 53/53 fielded, maximum absolute error below 7e−16).
- The timing sample starts immediately before writing the search request and ends after decoding its JSON-RPC response. It excludes process startup, indexing, the grader and tokenizer. Median initial FastAPI search times were 202.93, 200.58 and 207.41 ms for shipped, body and fielded respectively. Shared Intel macOS, uncontrolled OS caches, small samples and prototype instrumentation limit latency conclusions. Primary calls requested five JSON excerpts and Zustand requested three under its 8,192-byte ceiling. Token counts are for tool text. These are lookup-level observations with fixed labels, not agent success rates.

## Reproduce

Run `python3 -B benchmarks/jcodemunch-matched/bm25-survey/report.py` from the repository root to verify the complete roster and recompute the table from both records. It checks the stored ranks against the frozen anchors. Live reruns also check the source bytes.

Use the [matched suite setup](../README.md#reproduce) to obtain the manifest, pinned checkouts and Python dependencies. Add a clean Zustand v5.0.8 checkout as `$corpus/zustand`. Set `py` to the matched runtime’s Python executable and `corpus` to an absolute path. Use the repository Rust toolchain. Apply the patches only in the temporary source export.

```sh
study="$PWD/benchmarks/jcodemunch-matched/bm25-survey"
scratch=$(mktemp -d)
mkdir "$scratch/src"
git archive 46fb379146bf1decc236ecd95daf3fabfe18502f | tar -xf - -C "$scratch/src"
export CARGO_TARGET_DIR="$scratch/target"
(
  cd "$scratch/src"
  cargo build --locked --release
  cp "$CARGO_TARGET_DIR/release/astrograph" "$scratch/shipped"
  git apply --unidiff-zero "$study/content-and-fields.patch"
  cargo build --locked --release
  cp "$CARGO_TARGET_DIR/release/astrograph" "$scratch/initial"
  git apply --unidiff-zero "$study/retain-priors.patch"
  cargo build --locked --release
  cp "$CARGO_TARGET_DIR/release/astrograph" "$scratch/ablation"
)
for phase in initial ablation; do
  python3 -B "$study/verify_scores.py" "$scratch/$phase"
  "$py" -B "$study/collect.py" "$phase" "$corpus" "$scratch/shipped" "$scratch/$phase" "$scratch/$phase.json"
  python3 -B "$study/report.py" "$scratch/$phase.json"
done
```

The build patches are measured experimental overlays. Run them with caching disabled as in the collector. Keep the result directory to inspect failed rows and variation in elapsed time.
