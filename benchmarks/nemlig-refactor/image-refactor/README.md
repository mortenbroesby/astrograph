# Reusing the Nemlig thumbnail UI

The [held-out question, rubric and schedule](protocol.md) were frozen in commit `92596b0d` before the runs. All sessions used fresh temporary exports of the same 947 tracked blobs from Everyday Assistants `0780dc2d357f7c09751db156f3fdbbc922b42edb`. The archive was verified against the Git tree, including symlink targets.

## Outcomes

Codex used shell commands for all three runs where Astrograph was available without routing. One of those runs is excluded from cost comparison for reading prohibited instructions. With the separate routing instruction, both runs used Astrograph and fell back to shell reads. Every successful MCP search excerpt matched the pinned source at its reported byte range. The [answers, arguments, failures, native counters and score rationales](runs.json) are available for rescoring.

| Run | Protocol | Quality¹ | MCP OK / failed | Shell calls | Seconds | Input | Cached input | Output |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| N1 | Eligible | 4/4 + 4/4 | 0 / 0 | 12 | 51.02 | 213,800 | 187,776 | 1,539 |
| A1 | Eligible | 4/4 + 4/4 | 0 / 0 | 9 | 46.52 | 160,282 | 133,376 | 1,341 |
| A2 | Excluded | 4/4 + 4/4 | 0 / 0 | 13 | 45.56 | 163,623 | 137,472 | 1,833 |
| N2 | Excluded | 4/4 + 4/4 | 0 / 0 | 13 | 41.37 | 131,205 | 105,472 | 1,602 |
| R1 | Eligible | 4/4 + 4/4 | 7 / 4 | 3 | 34.51 | 119,694 | 93,184 | 1,010 |
| R2 | Eligible | 4/4 + 4/4 | 8 / 5 | 1 | 28.82 | 121,571 | 98,432 | 904 |
| A3 | Eligible | 4/4 + 4/4 | 0 / 0 | 9 | 37.26 | 122,540 | 98,688 | 1,329 |
| N3 | Excluded | 4/4 + 4/4 | 0 / 0 | 7 | 38.63 | 110,085 | 87,936 | 1,391 |

¹ Architecture and citation support. A fresh Copilot CLI 1.0.114 session using `mai-code-2-flash` received shuffled answers without run or condition labels and checked the archive with read-only source tools. This single judge scored all eight answers 4/4 in both categories and found no material contradiction.

N = native, A = Astrograph available, R = routed. The scheduled order was N1, A1, A2, N2, R1, R2, followed by the replacement A3 and N3. Four R1 requests set a limit of 20 and five R2 requests set a limit of 12. The tool rejected them because its maximum was 10. The agents recovered during the same sessions.

At matched passing scores, the clean native run took 51.02 s, 12 shell calls and 215,339 input-plus-output tokens. The two clean available runs took 37.26–46.52 s and 123,869–161,623 tokens **without using Astrograph**. The two routed runs took 28.82–34.51 s and 120,704–122,475 tokens, with 14 tool attempts each (including rejections). Subtracting cached input gives 27,563 uncached-input-plus-output tokens for the native run and 24,043–27,520 for routed runs. These are token counters, not prices. The clean native sample size, cache differences, delayed routed placement, and varying costs even without tool use preclude a causal efficiency claim.

Next test the default tool description or the discoverability of its hit limit on a different held-out task. Freeze the wording first and retain erroneous requests as failures. A policy change making routing automatic should be evaluated against ordinary native-tool performance across several independent questions.

## Reproducing the comparison

Build `cargo build --release --locked` from Astrograph `18e66b14` using Rust 1.90.0, copy the executable outside the shared Cargo output directory, and check its SHA-256 before and after every run. Extract a new `git archive` of the corpus for each session. Use Codex CLI 0.162.1 with this common argument vector, the archive as its working directory, and the frozen question as the final argument:

```sh
codex exec --ignore-user-config --ephemeral --skip-git-repo-check \
  -s read-only --disable apps --disable plugins --disable hooks --disable multi_agent \
  --enable skip_host_skill_discovery -c project_doc_max_bytes=0 -c 'web_search="disabled"' \
  --json -m gpt-6.1-terra -c 'model_reasoning_effort="medium"' -o "$ANSWER_FILE" "$QUESTION"
```

For the available condition, insert the following two arguments (each prefixed by `-c`) before the question. Substitute the actual paths in the TOML strings.

```toml
mcp_servers.astrograph.command="/absolute/path/to/the/copied/binary"
mcp_servers.astrograph.args=["serve","--root","/absolute/path/to/this/session/archive"]
```

Keep transport settings identical for any routed condition. Add only the exact instruction from the protocol as the per-invocation TOML value of `developer_instructions`. A routed run measures instructed use. The original available condition measures unprompted use.

An initial attempt requested a model unavailable to this Codex account and produced no answer. A subsequent preflight used a shared build output that another build replaced. Both preflights were excluded, the published schedule restarted with a copied binary, and the already-frozen prompts and scoring criteria stayed fixed.

## Protocol deviations and scope

The native shell could open host and repository instruction files manually even with custom instruction injection disabled. After the scheduled runs, an audit of shell commands and their output found explicit instruction reads in A2 and N2. We retained both and excluded them from quality-matched cost comparisons. We ran one replacement available/native pair after the two routed runs. A3 stayed within the observed source boundary; N3 explicitly read a repository skill, so it too is excluded. The extra pair and exclusions were decided after inspecting the trace. This leaves a single clean native observation. [Friction record](../../../.friction/active/2026-11-29-native-trial-instruction-reads.md)

N1, A1, A3, R1 and R2 had no observed explicit read of a prohibited instruction file. An `rg` command that excludes `AGENTS.md` or `SKILL.md` does not constitute such a read. For broader studies, enforce the permitted source boundary in the read tools themselves and freeze the handling of protocol violations before execution.

The isolated build reproduced SHA-256 `c934ee521dc4845553df6cb7a865cf6a2a8f6a64add203d8bf06ae571269e870`. The runner verified this digest for each scored attempt. CLI input counters include cached input. The cache column is the reported subset; add output separately when computing input-plus-output totals.
