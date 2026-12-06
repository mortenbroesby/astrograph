# Can an ordinary agent fix store notifications?

This calibration uses a real Zustand checkout with one injected regression. Repeated NaN should leave subscribers quiet. Switching between positive and negative zero should notify them. The agent can use its shell and editor in every condition. Two conditions also expose a code intelligence service through MCP. The prompt never names a tool.

This is an **unqualified calibration**. The twelve scheduled attempts produced six provider-access failures and six independently verified fixes. The original matched-environment gate remains unverified because the effective host-skill inventory was never recorded for the measured sessions. The grades and costs describe these sessions only.

## Reproduce the grades and costs

Run from the Astrograph repo root with Git, Python 3 and Node 24.13.0. These commands use committed evidence and incur no provider usage.

```sh
python3 -B benchmarks/store-fix/controls.py
python3 -B benchmarks/store-fix/metrics.py benchmarks/store-fix/collection.json
python3 -B benchmarks/store-fix/metrics.py benchmarks/store-fix/supplemental.json
python3 -B -m unittest discover -s tests -p test_store_fix_comparison.py -v
```

[The original protocol](https://github.com/mortenbroesby/astrograph/blob/e3903a1f494148902b8a0b3007d50fdc68d17792/openspec/changes/execute-competitive-code-intelligence/tasks.md#controlled-coding-outcomes) and [the follow-up](https://github.com/mortenbroesby/astrograph/blob/5d652fc07915d255cbcb1149a21d26fefbbc846d/benchmarks/store-fix/accessible-sol-protocol.md) froze the two cohorts separately. The source and test fixture retain the [upstream MIT licence](ZUSTAND-LICENSE). Read the exact prompt, tool digests, corpus archive and export hashes, client identity and individual isolation checks in [setup.json](setup.json).

Each trial starts from a separate export of Zustand commit `0ea8be27db13019819fc1c0492e5b672dd7b6f4b`. Upstream `src/vanilla.ts` has Git blob `a20f0f8ca5e70e49f86342c0284142341f534c07`. The unique mutation replaces the upstream SameValue comparison with strict inequality. An independent reviewer wrote the Node grader before provider dispatch. Upstream and an equivalent explicit SameValue condition pass all five checks. The injected defect fails NaN and both signed-zero transitions. A plausible NaN-only fix still fails both signed-zero transitions.

Each cohort used six fresh exports with 137 matched entries, Codex CLI 0.162.1, medium reasoning, one launch per slot and a 300-second deadline. Order was native, Astrograph, jCodeMunch, then reversed. Client settings disabled apps, plugins, memory, web search, hooks and user configuration. Filesystem probes verified the agent could read and edit its own corpus and could not read private or sibling fixtures. Repository processes had network access disabled. Optional MCP servers served their own checkout with isolated caches. jCodeMunch 1.108.501 was locally indexed without AI summaries. Astrograph used a locked release build with identical product sources at `6e58a24c` and `f26dca80`.

The collector retained scoped patches and CLI events. Replay applies each patch to the seeded source and affected baseline test files, checks changed bytes, and runs an independently held grader against the production file. Agent-written tests are inspected separately. All charged input and output tokens count, including cached input and reasoning within those totals. Setup seconds include every observed fresh setup. Tool inventory is separate from actual invocation. Schema tokens, whole evidence consumption, and counterfactual unnecessary calls remain unmeasured.

## Environment qualification

All twelve launches used the same client binary and host-skill discovery flag. The client reported that the flag enabled an under-development feature. The collector did not capture the effective skill inventory at dispatch, and no saved rollout was found for any measured session. The historical skill inputs are unavailable.

Two post-hoc checks found evidence of equality across slots. A network-denied discovery check found seven discoverable skills in every slot. A local prompt reconstruction with MCP startup omitted rendered five skills and produced a byte-identical skill section across all twelve slots. Neither check recovered the historical provider inputs. The original matched-environment gate remains unverified.

## Provider access

All six gpt-6.2-sol launches returned HTTP 400 `model_not_in_accessible_catalog` before a model turn. Each patch was empty and its final checkout retained the regression. Native consumed 9.454 launch seconds, Astrograph 8.208 and jCodeMunch 11.208. Including 26.043 seconds of per-slot setup, this cohort incurred 54.913 seconds. Token usage and cost per success are unknown. Early environment probes have no complete time ledger.

The separate gpt-6.1-sol eligibility request completed in 5.339 seconds using 11,654 provider tokens. It made zero tool calls. The new cohort retained the original prompt, seeded source, clients, grader, arm order and deadline. Its agent sessions are counted separately from the six access failures. [Eligibility receipt](eligibility.json)

## Observed coding outcomes on the accessible model

All six final checkouts passed the five independent checks. Each restored the exact upstream store implementation and changed only the existing vanilla-store test file in addition. The four sessions offered an MCP server made zero observed calls to it. The successful sessions used shell exploration and editing on this seeded task.

| Available tools | Correct fixes | Provider tokens per fix | Seconds per fix, including setup | Shell commands | Commands exiting nonzero |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native | 2/2 | 156,509 | 92.35 | 9 | 1 |
| Native + Astrograph | 2/2 | 180,949.5 | 77.48 | 15 | 3 |
| Native + jCodeMunch | 2/2 | 156,226.5 | 93.53 | 10 | 0 |

All per-arm counts, tokens and timings are descriptive. Two attempts per arm, zero observed calls to either server and the unverified environment gate leave retrieval effects and performance advantages unestablished. The original access failures retain 54.913 seconds of separately recorded overhead, plus the eligibility probe above. Provider usage for the access failures remains unknown.

The agents edited their code without human intervention during any measured session. The operator intervened between cohorts to qualify an accessible model. Each final store passed five checks covering repeated NaN, both directions of signed zero, ordinary subscription delivery and unsubscription, and object merge and replacement. The full upstream suite and the agent-authored Vitest tests were not independently executed. The isolated package runner was unavailable to sessions that tried it. Local Node checks gave the agents a fallback. Only top-level shell command exits are counted above. A successful compound shell command can include an earlier failed command.

**Next decision.** Keep this task as a grading control and leave the matched-environment qualification open. Next, independently label a modification whose correctness depends on following a workspace export across packages. Include a same-name decoy, retarget the export in a linked worktree, and check the actual modified consumer with a working project test command. Observe whether an ordinary agent carries the discovered symbol into a second operation and makes the correct edit. Freeze a third-party held-out repository before claiming transfer.

## Offline grader trust boundary

The original independent grader had SHA-256 `d3ae6c6079906c154150362f0a39896692fd83f2966a5f5423bbdd588679e21c`. Offline replay evaluates only four reviewed source byte sequences: upstream, the seed, the partial repair and the equivalent SameValue repair. All six collected successful production files match upstream exactly. The replay adapter checks the digest and executes the same bytes from memory. It refuses other source before running assertions. Qualify new implementations using a separately isolated evaluator before admitting their bytes to local replay.
