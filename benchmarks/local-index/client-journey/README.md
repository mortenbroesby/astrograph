# Can Copilot use Codex's index after an edit?

Codex CLI 0.162.1 inspected product selection in the pinned Nemlig source. The driver then changed rankProducts in that checkout to reverse a shallow copy before mapping. A fresh GitHub Copilot CLI 1.0.114 process reviewed the edit. Both conditions used the same release server with directed tool use. The persisted condition shared one cache directory across the two clients. The scan condition left the directory variable unset.

[Predeclared protocol and scoring](protocol.md) · [Initial answers and measurements](runs.json)

## Reproduce the journey

Use one fresh archive and one empty cache per arm. Keep the corpus, stdout event logs, answers, server diagnostics and cache in separate directories. Use the revision, edit, binary digest, order and verbatim prompts in the protocol. Expose search_code and read_selected through a stdio MCP server invoking the pinned executable with `serve --root ABSOLUTE_CHECKOUT`. Set `ASTROGRAPH_INDEX_STATS=1` and redirect server stderr to a per-client file. Set `ASTROGRAPH_CACHE_DIR` only for the persistent arm.

Run Codex with `exec --ignore-user-config --ephemeral --skip-git-repo-check -s read-only --json`, the gpt-6.1-terra model at medium reasoning, project_doc_max_bytes=0, web_search disabled and only the benchmark MCP entry. Disable apps, plugins, hooks and multi_agent, and enable skip_host_skill_discovery. Save the final answer separately. Wait for exit before applying the single return-statement edit. Start a fresh Copilot process with `--disable-builtin-mcps --no-custom-instructions --no-auto-update --no-ask-user --output-format json`, the benchmark additional MCP config, view/rg/glob and the two Astrograph read tools. Use a trial Copilot home without unrelated MCP registrations, preserve native authentication and set a 30-credit ceiling per invocation. Capture its native usage output file and final assistant message. The report records the actual model returned by the client.

## Interpretation

Score correctness and citation support independently. A valid retrieved excerpt can still become an imprecise citation in the final answer. The scan condition's initial Codex shell search with exit code 1 found no match. That attempt is included in tool counts. Native Codex input includes cached input as a subset. Copilot reports input, cache reads, cache writes and output separately. Provider token caches are distinct from Astrograph's local source index. Model choice and tool strategy can vary, and elapsed time includes client launch, model inference and provider traffic.

## Results

The release executable served all eight directed sessions successfully. In both cached handoffs Codex populated 132 declaration records and Copilot parsed the edited file once while reusing 131 unchanged files. Both scan handoffs reparsed all 132 files. In the initial pair, Copilot's actual MCP return in both arms matched live bytes 3888–4049 (half-open), lines 135–141, including the changed return statement. Each cached arm grew from 651,264 bytes after Codex to 655,360 after Copilot. The public scan responses were available without disk storage.

| Pair | Client | Mode | Seconds | Astrograph / other tool calls | Input / cached input / output¹ |
|---|---|---|---:|---:|---:|
| Initial | Codex | Scan | 52.084 | 3 / 3 | 80,418 / 64,896 / 786 |
| Initial | Codex | Cache | 30.164 | 1 / 5 | 80,589 / 68,608 / 768 |
| Initial | Copilot | Scan | 27.867 | 2 / 1 | 9 / 8,244 / 600 |
| Initial | Copilot | Cache | 26.912 | 1 / 4 | 12 / 15,273 / 862 |
| Replication | Codex | Scan | 35.207 | 5 / 2 | 98,985 / 82,688 / 879 |
| Replication | Codex | Cache | 42.066 | 1 / 6 | 116,595 / 99,840 / 830 |
| Replication | Copilot | Scan | 26.545 | 1 / 4 | 12,142 / 14,848 / 937 |
| Replication | Copilot | Cache | 31.654 | 1 / 5 | 16,283 / 26,112 / 793 |

¹ For Copilot the middle column is provider cache-read tokens. Initial scan/cache arms additionally wrote 6,052/3,923 provider cache tokens. Replication arms wrote zero. Copilot selected gpt-6-luna in the initial pair and mai-code-2-flash in the replication. Comparisons use the same model within a pair. Tool counts include an unsuccessful scan-arm Codex search in each pair. The [replication records](replication.json) retain native counters and answers.

**Rollout decision.** Keep scanning as the default. Persistence demonstrated correct reuse across real clients, but cold and immediate second searches cost more in the server benchmarks. The paired client runs provide no consistent elapsed-time or token advantage. The prompt explicitly requested Astrograph, and model tool choices varied. Independent unprompted adoption, generalized cost improvements and other client applications remain unverified. [Laptop setup and rollback](../../../README.md#opt-in-to-local-indexing) · [Resource and cache reset measurements](../README.md#response-first-declaration-trial)

### Independent scoring

A fresh scorer received shuffled labels, answers, the frozen rubric and pinned source plus the one-line edit. It had no condition or timing key. The initial scan/cache Codex answers each earned 2/2 facts and 0/2 and 1/2 citations respectively. Both linked the signature rather than the executable ordering statement. Both initial Copilot answers earned 3/3 for facts and citations. The first pair therefore did not meet the matched-quality gate.

In the reverse-order replication both Codex answers earned 2/2 facts and citations, and both Copilot answers earned 3/3 facts and citations. The scorer flagged the scan Codex phrase “maps each product in place” as imprecise because map creates a new array. No scored fact contradicted the source. At this matched quality the scan journey took 61.752 seconds and the cached journey took 73.720. Codex made seven tool calls in each arm. One scan-arm Astrograph request exceeded the 10-hit limit. Copilot made five calls with scan and six with cache. This is a single matched pair; keep its observed costs separate from a causal estimate.
