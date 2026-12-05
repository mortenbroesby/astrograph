# Which algorithm would improve code traversal?

Keep the shipped lexical scorer. The most useful next search experiment is choosing the right span inside a file Astrograph already found. For direct callers, invest in verifying the binding at the call site. The evidence below measures distinct parts of a developer journey.

## What jCodeMunch documents

The [whitepaper, §§3.4–3.5 and 9](https://github.com/jgravelle/jcodemunch-mcp/blob/836e4f2acc254431211455c5d98cc9248e5702fe/jcodemunch_whitepaper.pdf) describes an earlier, 12-tool system. It indexes declarations and retrieves a selected symbol by byte range. Its symbol search favors names and signatures, with smaller contributions from descriptions. Its headline token comparison uses coarse file reads as the baseline. It does not measure Astrograph or the cost of a complete cited answer.

The [technical manual, chapters 1–3 and 6](https://github.com/jgravelle/jcodemunch-mcp/blob/836e4f2acc254431211455c5d98cc9248e5702fe/UNDER_THE_HOOD.md) describes a later ranked-context operation. It combines lexical relevance over symbols, import-graph centrality, exact-name matches and optional embedding similarity. It also describes repository-specific tuning from retrieval history and optional compiler and runtime evidence. A task asking “which code should I read?” can benefit from combining these signals. A task asking “does this function call my target?” needs evidence of the relationship. Our comparator was version 1.108.473; the manual is pinned separately. We did not reproduce every documented channel.

## Controlled lexical comparison

Astrograph already computes passage BM25 with k1 = 1.2 and b = 0.75. Its shipped search also counts path words, changes the rank of supporting files, and recognizes exact expressions and declarations. It returns one excerpt per file. A useful baseline therefore includes the shipped scorer alongside simpler formulas. [Production search](../../src/search.rs)

| Scorer | Exact anchor in top 3, 15 questions | Mean reciprocal rank at 5 | Top-five result tokens, total | Frozen Zustand questions, top 3 |
| --- | ---: | ---: | ---: | ---: |
| Shipped Astrograph | 6 | 0.356 | 9,236 | 2/3 |
| Content-only BM25 | 4 | 0.233 | 9,413 | 2/3 |
| Fielded BM25, body plus weighted path | 4 | 0.189 | 9,664 | 2/3 |

Three rotated rounds on pinned Express, FastAPI, Gin and Zustand produced 162 public calls. All ranks repeated. The variant gives path matches weight two with no path-length normalization, and normalizes body length before term-frequency saturation. It tests one configuration. The production comparison also changes rank rules besides field weighting. Scalar reference checks used 53 synthetic passages. Token counts describe returned text and exclude the agent session. The measurements establish neither an optimum BM25 configuration nor general model performance. [Ranking study](bm25-survey/README.md) · [BM25F field-normalization research](https://doi.org/10.6028/nist.sp.500-266.enterprise-microsoft.robertson)

In a second comparison we restored the shipped path-role penalty, identifier priorities and definition-window rules as a group. Content-only BM25 then recovered **6/15** at both depths, matching the shipped result. The weighted-field scorer with the same rules recovered **5/15** at three and **6/15** at five. This establishes that the surrounding rules matter on this workload. It leaves the individual contribution of each rule unresolved.

## Where eight answers went missing

The three shipped results contained a labelled file on **14/15** published queries, but only **6/15** included a complete labelled implementation span. Eight failures returned a relevant file and the wrong lines. One missed every labelled file. This is coverage of a frozen sample of acceptable spans; other code can answer the broad questions.

We kept the same three files and changed only the Python excerpt. If the excerpt began inside a function or class, we started at its enclosing declaration and returned at most the original line and byte budgets. Coverage rose to **7/15**. The FastAPI error-handler hit moved from lines 25–34 to 20–26 and covered the labelled line 23. This is the same `request_validation_exception_handler` symbol the whitepaper retrieves at lines 20–26 in its worked example (PDF page 12). The whitepaper starts from a known symbol ID; our replay starts from the published words “error exception”. The experiment was informed by this known miss.

An explicit-expression control exposed the cost. The original excerpt for `exception_handlers[key]` included the assignment at line 1031. Moving to the header ended at line 1030 and dropped the requested expression. A default that always returns headers would regress this task. [All 15 rows and control](passage-selection-results.json)

**Next test.** Freeze new implementation, literal-expression and behavior questions before tuning. Hold the ranked files and response bytes fixed. Compare the current passage with choosing between the exact matched expression, the enclosing declaration and a short body excerpt. Score cited bytes and complete evidence independently for each query type. Reject a policy that improves header coverage by dropping exact expressions. Then measure total tokens and time per correct answer in a real agent session.

Reproduce from the repository root with the pinned inputs in the [lookup protocol](README.md):

```sh
python3 -B benchmarks/jcodemunch-matched/probe_passage_selection.py "$astrograph_binary" "$corpus_directory"
```

## Algorithms to test against specific failures

| Developer feature | Candidate | Test that would justify the complexity |
| --- | --- | --- |
| Find an implementation from a description | Fuse a lexical list with an independently useful symbol or semantic list. Reciprocal rank fusion combines rank positions without calibrating scores across engines. | First show that the extra list recovers labelled files or definitions missed by the lexical path. Freeze fusion settings and compare equal-budget held-out queries, indexing time and footprint. [RRF paper](https://doi.org/10.1145/1571941.1572114) · [GraphCodeBERT code-search work](https://arxiv.org/abs/2009.08366) |
| Choose which surrounding code to read | Rank a verified dependency neighborhood by proximity or personalized PageRank seeded at a selected symbol. | Compare with returning direct neighbors and a bounded breadth-first walk. Score coverage under a token budget, including low-centrality leaf handlers and misleading shared utilities. Graph rank prioritizes reading; confirm every reported call separately. [Aider repository maps](https://aider.chat/docs/repomap.html) |
| Find direct callers and references | Resolve the identifier at each candidate use to its declaration. For multi-hop paths, first try bounded breadth-first search over those verified relationships, with a visited set. | Count missing and incorrect relationships separately across aliases, shadowing, cycles and post-edit redirection. If cross-file resolution becomes the main failure, compare incremental stack graphs or compiler-supplied symbols. [Express pilot](../../engineering/backlog/174.md#direct-caller-traversal) · [Stack graphs](https://github.blog/open-source/introducing-stack-graphs/) |
| Fast literal occurrence search | Use positional trigrams to narrow candidate files, then verify matches against live bytes. | Measure common and rare literals, short queries, index size and stale-posting handling. Adopt only for a demonstrated scan-latency problem. [Zoekt design](https://github.com/sourcegraph/zoekt/blob/main/doc/design.md) |
| See what changed along a selected chain | Compare verified edges reachable from the selected root across two snapshots. | Distinguish added, removed and redirected destinations, suppress line-number drift and preserve evidence for each revision. The merged pilot covers a small JS fixture; ambiguous bindings and broader product coverage remain open. [Edit-chain experiment](edit-chain/README.md) |
