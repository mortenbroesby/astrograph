# Should Astrograph add local vector search?

**Defer vector search.** Valid client queries exposed thumbnail discovery misses, but this local embedding model recovered fewer labeled facts than the existing scanner on those queries. Adding dense results to lexical and exact-symbol results did not improve description-query recall. Keep the benchmark for a second independently labeled refactor task before reconsidering a runtime dependency.

## What the clients missed

The two directed thumbnail sessions supplied six distinct description queries and six successful identifier controls. For example, “product thumbnail” reached a data-flow step but neither implementation assembled enough evidence within that query to cover a full labeled group. “Product picker” scored zero groups across all three methods. The source uses names such as ProductVisualImage and displayedViews. Some query words also occur in deployment or fixture code. A blind grader identified a Docker container image build among the unsupported passages. The observed misses combine terminology, ranking, passage boundaries and multi-file reasoning; the experiment cannot attribute all misses to vocabulary. Nine historical calls with invalid requested limits were excluded from retrieval scoring.

| Method | Description group recall | Unsupported description passages | Identifier group recall |
|---|---:|---:|---:|
| BM25 plus exact declaration | 7/24 | 23/40 | 14/24 |
| Dense only | 2/24 | 26/36 | 13/24 |
| Equal-weight reciprocal rank fusion | 7/24 | 23/38 | 15/24 |

Group recall counts four frozen anchor groups across six queries per stratum. A trace requires two distinct connected steps. The denominators count repeated probes of the same task, not independent tasks. Unsupported counts use separate method-blind judgments on all 49 distinct returned description passages. Seventeen supported at least one concrete step or policy and 32 did not. Each occurrence is counted in its method's column. These judgments assess retrieved evidence, not false statements in a generated answer. The identifier control ProductThumbnail gained two groups with fusion, while IMAGE_ORIGINS lost two. A single aggregate control-point gain does not justify shipment.

## Boundaries and costs

The corpus contained 157 eligible files and 4,600 bounded passages. Each method returned at most eight distinct files in the same 4,096-byte synthetic tool-result envelope. Every emitted excerpt was checked against current bytes and line coordinates. Two fresh archives and two vector builds returned identical ranked spans. This benchmark did not run an answering agent.

On the shared Intel Mac the recorded second run needed 0.258 s to enumerate and prepare passages, 0.345 s to load the model and 0.084 s to encode the full matrix. The local snapshot occupied 17,577,887 bytes including tokenizer, config and model card. The float32 matrix used 4,710,400 bytes excluding metadata and process overhead. Dense query encoding and ranking took a median 2.13 ms across description probes with everything in memory. The scanner's two sequential live stdio searches took a median 1.314 s. Fusion additionally spent a median 0.052 ms merging ranks. The dense timing excludes live discovery, freshness checks, envelope assembly and server startup. It is unsuitable as an estimate of production speedup. This trial measured full rebuild cost; incremental vector updates and peak process memory were unmeasured.

## Reproduce

Use the pinned [local model snapshot](https://huggingface.co/minishlab/blink-code-16M-int8/tree/fab6ed20c9564d7c2b285cabcb977b21544bcd2c) with model2vec-rs 0.5.1, NumPy 2.5.5, ripgrep and the Rust release executable from the client trial (SHA-256 93ef5a87855bca1257af0e737ac4588c008ff29a122a07ae1ae7b9834c832037). The model weights have SHA-256 afaf3ca9c7b23fe7f15f2b815b3c506f2aa2440c0d0482a2d5c2e453c09aa625. The benchmark reads an existing local snapshot. The product gains no model dependency.

```sh
HF_HUB_OFFLINE=1 OPENBLAS_NUM_THREADS=1 python benchmarks/semantic-trial/run.py \
  /path/to/everyday-assistants /path/to/astrograph /path/to/model-snapshot
```

The driver exports the pinned Git revision, verifies source slices, checks the baseline trigger and emits JSON. Compare the ranked spans and scores rather than requiring identical wall times. [Frozen protocol](protocol.md) · [Scored queries and measurements](results.json) · [Blind passage adjudications](passage-grades.json)
