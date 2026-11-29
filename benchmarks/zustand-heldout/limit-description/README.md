# Does displaying the search limit change cost per grounded answer?

**Accept for independent replication.** All eight answers established the four original Zustand hook facts with full source citations. The explicit description reduced aggregate provider tokens and elapsed seconds per grounded success. The control remains the default. This is a benchmark-only change on one previously public question.

| Four attempts in each arm | Control | Explicit range and default |
| --- | ---: | ---: |
| Grounded successes | 4 | 4 |
| All provider tokens | 227,267 | 186,243 |
| Tokens per grounded success | 56,816.75 | 46,560.75 |
| All client seconds | 71.347 | 61.251 |
| Seconds per grounded success | 17.837 | 15.313 |
| Input (cached / uncached) | 225,892 (202,112 / 23,780) | 185,036 (156,800 / 28,236) |
| Output (reasoning subset) | 1,375 (0) | 1,207 (0) |
| Rejected out-of-range limits | 2 | 0 |
| Model tool rounds | 13 | 10 |
| All tool invocations (native fallback calls) | 14 (5) | 9 (2) |

Provider cache writes were reported as zero. Candidate uncached input rose by 4,456 despite the lower total. No applicable price or provider-internal resolved model was observed. Monetary cost remains unknown. Model and effort were observed in the actual inference requests. Real elapsed time includes startup, retrieval and shutdown. Portable counts measure stated observed components and have a separate boundary.

| Pair | Order | Control tokens / seconds | Candidate tokens / seconds | Candidate minus control |
| --- | --- | ---: | ---: | ---: |
| 1 | Control then candidate | 40,162 / 14.78 | 52,933 / 15.12 | +12,771 / +0.34 |
| 2 | Candidate then control | 52,404 / 16.46 | 39,886 / 11.88 | −12,518 / −4.58 |
| 3 | Control then candidate | 67,831 / 20.04 | 40,403 / 17.69 | −27,428 / −2.35 |
| 4 | Candidate then control | 66,870 / 20.06 | 53,021 / 16.56 | −13,849 / −3.51 |

## Treatment, source and decision

The prelaunch freeze is 5be8603cdbbcb4603e21f284de766df0d3ba6b28. Both arms use the original matched study’s pinned Zustand Git tree, source-only prompt, blinded grading policy, Codex 0.162.1, explicit gpt-6.1-terra at low effort, 500,000 configured context and 100-second model-command deadline. Each arm gets an identical fresh source export, a new cache and the same checkout-scoped Astrograph release, macOS sandbox, stdio adapter and server command. Only the candidate's search_code limit description changes to “Number of results to return, from 1 to 10. Defaults to 5.” Both arms reserialize tools/list identically. The raw server continues to enforce the same numeric range and default in both arms. There is no token or monetary hard cap; each slot permits exactly one launch.

All four control sessions received the original discovery declaration. All four candidate sessions received the visible range and default. Exact UTF-8 description hashes, delivery ordinals, measured tiktoken 0.14.0 o200k_base counts, numeric tool arguments, failure/retry details and server inventory receipts are preserved per slot in observations.json. Each observed declaration cost 239 portable tokens in control and 259 in candidate. All eight sessions used Astrograph. Slots 2, 5, 7 and 8 also read local source through shell tools. Slots 5 and 8 retried the rejected limit 20 with 10. Slot 6 incurred a different tool error. No out-of-corpus reads were observed. The grader received shuffled IDs, original source, rubric and final answers, without trial order, usage, timing or tool identities. The frozen independent grade digest is 05a2ae1b7b0d02af5290cffb31b14c18e74c3115f59f05d55ed9ffdaf36c9cff (compact sorted UTF-8 JSON, unescaped Unicode).

Heavy local engineering gates and builds were paused. One-minute host load at launch still ranged from 15.8 to 22.4. Provider cache sharing and nondeterministic agent workflows remain possible. Four pairs cannot isolate a stable latency effect or generalize to new questions. Three pairs improved on both measures; pair 1 worsened on both. This result qualifies the description for a separately labelled replication task. A lost grounded pass, missing delivery or incomplete cost evidence withholds a benefit decision; a regression in either primary metric rejects the intervention. [Issue #225 report](https://github.com/mortenbroesby/astrograph/issues/225#issuecomment-7256744923)

## Reproduce the evidence

From the repository root run the following read-only command. It checks artifact hashes, including the prelaunch manifest, verifies source and semantic grades, totals provider subsets, recomputes both primary rates and paired deltas, then exercises the wrong-source and missing-intervention controls. The first substitutes a shorter plausible answer with citations only to the adjacent implementation; its four unsupported facts fail while incurred costs are retained. The second removes the model-visible intervention and requires an inconclusive result. The controls modify in-memory copies.

```sh
python3 -B benchmarks/zustand-heldout/limit-description/experiment_replay.py
python3 -B -m unittest discover -s tests -p test_limit_description_experiment.py -v
```

On the original operator host the controller mounted private evidence in the ignored target/replay-review/limit-description directory. The command below reopens all eight original client receipts and private inference requests, checks the source with the independently pinned Git object database, validates observed model and tool invocations, verifies the actual control/candidate declarations, and replays both negative controls. It emits sanitized counts, hashes and grades. The separate adapter check uses a disposable synthetic fixture, verifies the release digest, sends initialize, tools/list and tools/call to the real server, and confirms both adapters preserve every tested field except the candidate description.

```sh
python3 -B -O benchmarks/zustand-heldout/limit-description/check_receipts.py target/replay-review/limit-description
python3 -B benchmarks/zustand-heldout/limit-description/check_adapter.py target/replay-review/limit-description/astrograph
```

For a fresh commissioned study, arrange a quiet local window. Use the original release and pinned Zustand Git object, copy the verified executable to astrograph in your private study parent, and create an empty mode-0700 roster directory under /private/tmp. Running this command consumes provider usage.

```sh
python3 -B benchmarks/zustand-heldout/limit-description/study_capture.py run --private "$PRIVATE_PARENT/roster" --repo "$ZUSTAND_REPO" --binary "$PRIVATE_PARENT/astrograph"
python3 -B benchmarks/zustand-heldout/matched/blind.py "$PRIVATE_PARENT/roster" "$PRIVATE_PARENT/blinded"
uv run --offline --no-project --python 3.12 --with tiktoken==0.14.0 python -B benchmarks/zustand-heldout/limit-description/study_collect.py "$PRIVATE_PARENT" "$NEW_OBSERVATIONS"
```

Before collection, inspect the actual nested source/tool receipts and record one source-audit.json entry per scheduled slot. The entry includes scope (only_corpus, unknown or violated), whether native fallback was observed, and an audit rationale. Grade only the shuffled blind directory. Keep private raw transcripts and the blind ID map outside version control. No scheduled trial was replaced, omitted or rerun.

The initial bounded implementer recorded the previous pilot's invalid-limit example and ran its fifteen existing checks, then exited before writing the new replay because the eight new results were missing. The controller completed the original claim and preserved the real outcomes and that failed implementation attempt.
