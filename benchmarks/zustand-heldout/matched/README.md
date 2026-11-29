# Matched native and directed Codex journeys

## Preflight

The original account rejected explicit gpt-6.2-sol with HTTP 400. A separate unscored tool-free probe resolved the default request to gpt-6.1-terra. An explicit gpt-6.1-terra probe then completed with provider usage. Freeze Codex 0.162.1, explicit gpt-6.1-terra, low reasoning, configured 500000-token context, and a 100-second wall deadline. Count all eight scheduled slots. The client exposes no verified hard aggregate token or money ceiling here. Bound cost by one model-command launch per slot, at most eight launches, and no replacement launches. Record actual limits, requested and trace-observed model with their boundary, host load, usage and portable coverage. Disable unrelated integrations, memories, apps and web search. Require fresh isolated source, sealed labels and an independent out-of-corpus read control before scoring.

On Intel macOS 13.7.8 with Homebrew 7.0.6 the pinned local formula resolved in a temporary tap. The dry run proposed installing LLVM, Rust, Python and OpenSSL and upgrading twelve shared dependencies. The tap was removed. The pilot uses the independently verified locked release of 0959554b15cbbe97bc32b2b9633b3290953e0393, binary SHA-256 a1c41f6d5bfe064515b4e8969d45e35d4a994e85364360fba5e0ba4309ada230. Its native stdio source-oracle check passed. Reproduction instructions and build flags are in benchmarks/local-index/resource-trials/builds.json. The corpus revision is 0ea8be27db13019819fc1c0492e5b672dd7b6f4b with Git tree 675dfd895848533c6a984399f45fb8a43067e204.

## Observations

Eight ephemeral sessions completed the fixed AB/BA roster on this one published question. A separate reviewer graded shuffled final answers with the original oracle, source and answer hashes. All eight answers passed all four semantic and source checks. The adjacent comparator file alone was rejected by the negative control.

| Workflow | Grounded / scheduled | All provider tokens | Tokens per grounded success | All seconds | Seconds per grounded success |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 4/4 | 165,490 | 41,372.5 | 72.73 | 18.18 |
| Directed | 4/4 | 174,240 | 43,560 | 94.26 | 23.57 |

Directed minus native provider tokens ranged from −1,215 to +12,183 across the four equally graded pairs (median −1,109). Three pairs used fewer directed tokens. One additional inference reversed the aggregate difference. Directed minus native seconds ranged from −2.69 to +23.09 (median +0.57). The one-minute host load at launch ranged from 47.1 to 173.4. Local engineering gates for #271 and #273 overlapped the study. The data provide no stable timing advantage.

Native input was 164,422 tokens, including 130,432 cached and 33,990 uncached. Directed input was 173,147, including 149,760 cached and 23,387 uncached. Output was 1,068 and 1,093 respectively. Reasoning tokens (14 and 30) are subsets of output. Cache writes were reported as zero. Dollar cost is unknown. Portable observed-component counts use tiktoken 0.14.0, o200k_base. Each row preserves observable tokenized calls, results, messages, rounds, schema counts and omissions; whole-context tokens remain unknown. The observed model and effort come from outgoing inference payloads. A provider-internal resolved model alias was unavailable.

All four directed sessions used Astrograph exclusively for source retrieval. Two initially supplied invalid search limits (12 and 20) and retried with 10. Every directed session received the same discovered TypeScript declaration showing `limit?: number;`. Its UTF-8 description digest is in each directed record. That delivered description omitted the range and default. The pinned MCP server advertises integer, minimum 1, maximum 10 and default 5. An empty discovery list in the native arm means no such description was observed there. One controlled follow-up could put the range in the property description and check its delivered rendering and failed-call frequency. These observations do not establish causality, generalization, unprompted adoption, post-edit behavior or cross-worktree isolation.

## Offline replay

From the repository root run the following. Both commands read committed sanitized evidence. The second exercises a plausible wrong-source answer, missing attempts, forged provider totals, null and zero denominators, changed source and a newly failed attempt.

```sh
python3 -B benchmarks/zustand-heldout/matched/matched_replay.py
python3 -B -m unittest discover -s tests -p test_matched_codex_zustand.py -v
```

The pre-launch manifest was committed at e284ef28b1be35c04ce1c04ab44fcc1726e9c497. Replay checks its SHA-256, frozen prompts, grader policy, source bytes and accepted provider parser, verifies the blind answer hashes, then recalculates grades and costs. The independent semantic decisions remain evidence to inspect; local replay checks their cited lines. Source excerpts retain the Zustand MIT license under source/. Public records include only these public task answers, audit summaries and measurements. Private trace payloads stay with the operator.

The replay reports each provider subset separately; cached input is included in input, and reasoning is included in output, so these subsets must not be added to the total again. Quality failures include named reasons and per-fact source completeness. Equivalent source spans outside the original labelled lines still require independent approval and are not currently accepted by replay; none of the eight retained passing grades needs that fallback.


A fresh study consumes provider usage. Recreate the pinned client, model, release and Git objects, then run the following on macOS. Choose a newly created mode-0700 directory under /private/tmp, an existing pinned Zustand git repository, and the validated release path. The launcher refuses to replace an existing scheduled slot.

```sh
python3 -B benchmarks/zustand-heldout/matched/capture.py run --private "$PRIVATE_ROSTER" --repo "$ZUSTAND_REPO" --binary "$RELEASE"
python3 -B benchmarks/zustand-heldout/matched/blind.py "$PRIVATE_ROSTER" "$NEW_BLIND_REVIEW_DIR"
```

The private collection layout has roster/ holding slot directories and astrograph holding the pinned executable. Inspect every observed tool invocation and result against each sealed source export, and enter the scope, counts and rationale in source-audit.json keyed by slot. Give the shuffled directory alone to an independent grader. Given the completed roster and private audits, rebuild sanitized observations with the pinned portable counter.

```sh
uv run --offline --no-project --python 3.12 --with tiktoken==0.14.0 python -B benchmarks/zustand-heldout/matched/collect.py "$PRIVATE_PARENT" "$NEW_OBSERVATIONS"
```

The bounded native implementation attempt ended after recording its failed test discovery and inspecting pins, before building the runner. The controller preserved that failed attempt, then implemented the launcher and replay directly under the original claim. All eight scheduled study attempts are accounted for separately.

## Independent verification receipts

The [issue #225 report](https://github.com/mortenbroesby/astrograph/issues/225#issuecomment-7256111359) records the eight measured outcomes, study limitations and next experiment. The [independent review](https://github.com/mortenbroesby/astrograph/pull/274#issuecomment-7256265550) records checks of eight raw inference and tool streams plus missing-protocol and wrong-source controls. Prelaunch and pilot evidence remain at their original commits.

The separately reviewed equivalent-span register binds any approved alternative to a fact, exact source bytes, revision, oracle, rationale and reviewer. A source-coverage match may combine multiple cited ranges or satisfy an approved equivalent set. The original eight answers required no additional equivalent sets. Proposing alternatives requires independent review and preserves the original oracle. Comparator-only evidence cannot enter the register as support for a hook fact.

On the original operator host the controller prepared private read-only inputs under the ignored target/replay-review/matched directory. It contains a pinned Zustand Git object database, the original executable, model event/trace receipts and an issue #225 REST receipt. From the worktree root run the following before record cleanup. The cross-check prints counts, statuses and public identities only. It binds the exact private answers, request model/effort, tools, final counters and process timings to each public observation and independently verifies both source files against the upstream Git revision. It compares the prelaunch commit time with original trace start times, subject to the same host clock. To inspect a particular record, use the corresponding slot's events and traces locally and disclose only sanitized conclusions.

The default check also replaces citations in a retained directed answer in memory with the adjacent comparator, replays the scorer and requires all four source failures while preserving attempt and arm costs. It also removes one scheduled attempt in memory and requires a roster rejection. The JSON output names both controls and the preserved costs. It validates the prepared prior peer-review receipt by ID and body digest; that receipt covers an earlier head and does not replace independent review of later changes. No new sessions are launched. This improves the reproducibility of the review action, not the measured study outcome: the directed arm still cost more overall, and the existing native-read fallback remains available when Astrograph evidence is insufficient. Four pairs on one public question and the heavily loaded host limit the comparison.

```sh
python3 -B benchmarks/zustand-heldout/matched/check_private.py target/replay-review/matched
git --git-dir=target/replay-review/matched/zustand.git rev-parse '0ea8be27db13019819fc1c0492e5b672dd7b6f4b^{tree}'
```
