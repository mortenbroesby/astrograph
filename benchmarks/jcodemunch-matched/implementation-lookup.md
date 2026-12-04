# Ranking implementation source in the matched lookup

On the frozen Express, FastAPI and Gin lookups, prioritizing implementation paths and exact named definitions recovered two extra top-three implementation spans. All four earlier successes remained in the top three. In FastAPI, the single-word query `middleware` now returns the application method containing the labeled registration statement at line 4718. The exception-handler lookup still misses the labeled lines. The benchmark measures source retrieval. Each question can have other relevant evidence.

The baseline and both candidates used the [original inputs, tokenizer and public stdio probe](README.md#reproduce). The baseline used main at `5025faa1`. The [path-weight experiment](https://github.com/mortenbroesby/astrograph/commit/da132f09e161142ddba7142eee21f479ab6d9b3b) halved the lexical score for test, example or documentation paths on unscoped queries without explicit intent for those roles. It found an additional Express implementation but still scored zero on FastAPI. The [combined change](https://github.com/mortenbroesby/astrograph/commit/12e47136f459f52ee77c28cc06b31b423101582f) also prefers a lexically matching named definition for whole-identifier queries and returns a bounded window beginning at the declaration. Source bytes and coordinates were checked for every returned excerpt.

## All 15 lookups

Each rank is the first source-exact anchor in the first five Astrograph excerpts or three expanded JCodeMunch symbols. A dash means no match. Token columns count the complete top-three MCP text responses under the [published protocol](README.md#what-is-counted).

| Repository | Query | Base rank | Path rank | Combined rank | JCodeMunch rank | Base tokens | Path tokens | Combined tokens | JCodeMunch tokens |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| express | router route handler | — | 3 | 3 | — | 378 | 289 | 289 | 506 |
| express | middleware | — | — | — | — | 391 | 329 | 329 | 633 |
| express | error exception | 1 | 1 | 1 | 3 | 345 | 318 | 318 | 645 |
| express | request response | 2 | 1 | 1 | — | 316 | 249 | 249 | 990 |
| express | param bind | — | — | — | — | 368 | 310 | 310 | 942 |
| fastapi | router route handler | — | — | — | — | 349 | 332 | 332 | 1782 |
| fastapi | middleware | — | — | 1 | 1 | 155 | 155 | 433 | 1304 |
| fastapi | error exception | — | — | — | 1 | 304 | 390 | 390 | 762 |
| fastapi | request response | — | — | — | — | 376 | 420 | 420 | 4199 |
| fastapi | param bind | — | — | — | — | 382 | 440 | 440 | 554 |
| gin | router route handler | — | — | — | — | 354 | 375 | 375 | 958 |
| gin | middleware | — | — | — | — | 335 | 460 | 460 | 1168 |
| gin | error exception | 1 | 1 | 1 | 1 | 364 | 357 | 357 | 557 |
| gin | request response | 1 | 1 | 1 | 3 | 363 | 404 | 404 | 1074 |
| gin | param bind | — | — | — | — | 845 | 513 | 513 | 642 |

The top-three totals were 5,625 tokens for baseline, 5,341 for path weighting, 5,619 for the combined change and 16,716 for JCodeMunch 1.108.473. The new comparator replay reproduced every published row count and its five anchor matches. Two comparator source bodies failed the existing contiguous-span check. Coverage differed across tools, so these totals cannot establish cost per grounded answer.

- Five excerpts (JSON), baseline / path / combined: 9,837 / 9,028 / 9,236 tokens.
- Five excerpts (auto), baseline / path / combined: 9,791 / 8,982 / 9,236 tokens.

## Independent transfer check

A reviewer froze three [Zustand questions and source labels](heldout-zustand.json) before seeing either candidate. Each run used three results and an 8,192-byte ceiling. A correct file with the wrong passage earned zero. The test-specific question required evidence in the test. The replay rejected the wrong-intent excerpt for every case.

| Question | Baseline rank → combined | Content tokens | Serialized result bytes |
| --- | --- | ---: | ---: |
| Remove a vanilla store listener | Miss → miss | 447 → 447 | 3,382 → 3,382 |
| Values delivered to an eager listener | 2 → 1 | 431 → 381 | 3,390 → 3,040 |
| Test for eager listener arguments | 1 → 1 | 431 → 431 | 3,390 → 3,390 |

Both candidates returned identical results on these three questions. At the same two successes, payload fell from 862 to 812 tokens. Hono's two exact-expression lookups and all four scoped uses also passed. These small checks establish transfer for the path signal and leave the definition-window gain on independent repositories open.

Run the original probe for each revision, then use the same pinned environment for the independent check:

```sh
"$scratch/.venv/bin/python" -B benchmarks/jcodemunch-matched/probe_heldout.py "$zustand_checkout" "$binary"
python3 -B benchmarks/ranking-probe/check.py "$binary" "$hono_checkout" --scope-limit 10
```

## Client and runtime checks

A fresh read-only Codex session was asked to use the single-word lookup to explain the FastAPI middleware decorator. It called Astrograph, checked the returned file with the shell, and correctly cited lines 4718, 4719 and 4721 for registration and both return values. This was directed use.

Five alternating pairs on Intel macOS measured process startup, initialization, the first uncached FastAPI `middleware` search at limit three, and shutdown. Main took a median 209 ms (203–1,070 ms). The combined change took 226 ms (200–935 ms). This one-query sample does not establish a speed advantage. A UTF-8/CRLF window of 4,091 bytes stayed below the 4,096-byte cap and matched source bytes with caching disabled, on a cold index and after a cached restart.

A review fixture exposed a declaration window that stopped at the header when a TypeScript opening brace or Rust `where` clause began on the next line. The corrected public lookup returns the body through the closing brace in both fixtures, with exact byte ranges and the following item excluded. [Review case](https://github.com/mortenbroesby/astrograph/pull/442#discussion_r4806646945)

## Interpretation and limits

Use the combined ordering for unscoped lexical search. Scope and source identity continue to come from the returned path, coordinates and excerpt. A Python triple-quoted example containing a definition-shaped line ranked ahead of the actual function in a separate two-file check. This ranking cue can select a code example. Use a binding-aware operation when the task requires proof of a declaration.

The next measured FastAPI miss is `error exception`. The path prior promoted the correct handler file, but its best 12-line passage began at line 25, after the labeled definitions at lines 15 and 23. Even an exact file filter on the baseline returned that passage. Test whether a multiword query can retrieve the matching declaration and body together while preserving queries explicitly asking for tests.

## Replay evidence

The [per-query record](implementation-lookup-results.json) includes the source-exact anchor ranks, payload counts and executable digests for the baseline and combined candidate. On the [30 explicit-intent requests](probe_intent.py), prefixing each original query with `tests` or `examples` returned identical responses in both versions. Those 30 checks measure preservation of results. The independent Zustand questions measure relevance.

At depth five, Astrograph covered 4/15 on main and 6/15 with the combined change. A separate comparator run expanded all five symbols returned by the same search. It covered 6/15 and used 28,258 content tokens. The first three source reads reproduced the published-protocol result on every row. The additional reads belong only to this depth comparison.

Use the [original reproduction commands](README.md#reproduce) for the published three-source workflow. To repeat the extra checks, use the same environment and pinned repos:

```sh
"$scratch/.venv/bin/python" -B benchmarks/jcodemunch-matched/live-jcm.py "$scratch" "$scratch/.venv/bin/jcodemunch-mcp" "$scratch/astrograph.json" --source-limit 5
"$scratch/.venv/bin/python" -B benchmarks/jcodemunch-matched/probe_intent.py "$scratch" "$base_binary" "$binary"
```

Formatting, Clippy, debug and release builds, 31 Rust tests, selection freshness and the 31 frozen stdio observations passed. The worktree suite ran 16 cases against each build, including the tied-hit and checkout-isolation check. The macOS filesystem could not represent the non-UTF-8 filename required by one case, which was skipped on both runs.
