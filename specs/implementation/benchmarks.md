# Measuring the cost of a correct answer

Run the baseline before choosing a parser, storage engine or model. Maintain two suites. A deterministic replay measures retrieval against labeled source evidence. A client study first asks Codex CLI to answer the labeled questions with citations. A hit in the replay is useful even when the client study shows the agent could not turn it into an answer.

## When is a behavior verified?

**Done means a second reader can repeat the check and tell which answer
the evidence supports.** A repeatable failure can settle the question.
If a required check is missing, leave the claim open.

### Study the question

Read the existing task and handoff first. Pick up where the last run stopped.
For a new question, write a short brief in that record before running either
tool. Who needs the answer? What will they do, in which checkout? What
facts, alternatives and refusals count, and within what budget? List the
permitted inputs and actions under the [clean-room rules](../../.agents/instructions/clean-room.md).
Pin the public reference and installed version separately.

Write down a prediction and what would disprove it. For example, “After
incremental indexing the method matches the edit. The original bytes would
disprove that, even if the tool reports the result as fresh.”

### Build the check

Label the path, owner, coordinates, exact bytes and exclusions from the
fixture before looking at either answer. Bind each reply to the checkout
and edit that produced it. Try a correct answer and the allowed alternatives.
Then try a same-name decoy, stale bytes, a sibling checkout, a shifted span
and missing evidence. If a wrong answer passes, fix the check and regrade.

### Check what happened

Start isolated and vary one condition at a time. Keep private records of
requests, complete replies, failures, preparation, waits and follow-ups to
the first correct answer. Report ordinary use and forced recovery separately.
For deterministic pilots run each condition in at least two fresh environments.
Have a second reader check the labels, sequence and counterexamples.
Resolve disagreements or narrow the finding. Test unseen cases before
generalizing.

As evidence arrives, mark each prediction supported, refuted or still open.
Link every finding to the check that establishes it. Keep explanations you
haven't tested separate from observations.

### Decide what is done

Answer all three questions in the existing record. The
[Parcel result](../../benchmarks/comparators/parcel-refresh.md#results-and-decision)
shows why the answers can differ.

| Question | When can you say yes? | Parcel example |
| --- | --- | --- |
| Is the observation verified? | A reviewer reproduced the result and checked the evidence against the independent labels. | Yes. After restoring the timestamp, both incremental runs returned the original method. |
| Did the developer finish the action? | Every required fact is correct, current and within budget. A safe refusal leaves retrieval incomplete. | No at that step. A separate full rebuild recovered the edit. |
| Should Astrograph change? | The check exposes a gap in Astrograph or measures a saving at equal quality within agreed limits. | Retain live verification. All checked Astrograph excerpts matched the file. |

Before handing off, mark each step done or blocked with a reason. Give the
next reader the evidence, what remains unknown, the next check and any
misleading result to watch for. If the answer is settled, state what would
reopen it. A product change is complete only after a public regression test,
independent review, exact-head CI, integration and installed replay.

This adapts [Craft Anything’s investigation and handoff guide](https://github.com/storytold/craft-anything/blob/d7eb8884efb6ffda552cbd171697ef12753a65de/crates/setup/src/skill.md#L41-L57).
Its [validation report](https://github.com/storytold/craft-anything/blob/d7eb8884efb6ffda552cbd171697ef12753a65de/docs/STATUS.md#L974-L995)
allows a usable build with outstanding comparisons. For Astrograph, report
each unverified behavior explicitly even when the build works.

## Version the questions and answers

Start with a tiny hand-verifiable TypeScript fixture and the original Astrograph checkout pinned at 2da8774. Add an unrelated permissively licensed repository before tuning ranking. Record corpus commit, local edit patch, prompt, acceptable paths and byte ranges, alternative valid evidence sets, expected answer facts and reasons to abstain. Review labels manually against source. Split tuning and held-out tasks by repository or feature before running comparisons.

| Task family | Example | Correctness test |
| --- | --- | --- |
| Exact definition | Two packages declare the same name | Both matches appear and each selected body agrees byte-for-byte with disk. |
| Concept discovery | Locate where ignored files are excluded without supplying the function name | The answer identifies the actual filter and cites its decision. |
| Cross-file behavior | Trace a lookup from client request to source extraction | Citations cover every required hop with the correct relationship type. |
| Negative and partial | Ask about a missing name or an unsupported file | Report absence only within verified coverage. |
| Edit and isolation | Rename a declaration in one of two worktrees | Each client sees its own current bytes. Old handles report staleness. |

## Compare equivalent work

1. Capture a targeted ripgrep plus bounded range-read workflow. Include failed searches. Also run Codex CLI’s ordinary tools with Astrograph disabled to measure its native behavior.
2. Replay the original TypeScript Astrograph at a pinned revision. Record setup failures and unsupported tasks explicitly. Add pinned Semble and SigMap runs for the task families each supports. Include a pinned jCodeMunch run for orientation, exact reads, references and budgeted bundles. Record its advertised tools, enabled analysis features and index state. For orientation, compare the files and declarations selected by a pinned Aider repository map at the same token allowance. Score the map on discovery rank and coverage. Compare end-to-end answer cost only for runs that also perform expansion and produce a scored answer. Allow each tool its normal discovery and expansion flow.
3. Hold corpus, prompt, budgets and scorer constant across conditions. For live clients, record client build, model, settings and exposed tools. Start fresh conversations, alternate run order and repeat each condition at least three times. Separate cold process and empty index, warm index with fresh client, and post-edit runs.
4. Save a machine-readable row per task and run with revisions, tool sequence, raw sizes, token counts, timings, citations, score and failure reason. Keep raw local source and private transcripts off published reports.

For the behavior-tracing presentation trial, fix candidate order and response limits. Compare excerpts on discovery with compact candidates followed by selected reads. Record the first correct selection, actual bytes per response, follow-up calls, fallback reads and missing evidence. Grade the connecting expression at each hop. Include a plausible sibling export in the correct file as a negative control. [Trial tasks](../../openspec/changes/trace-frontend-behavior/tasks.md)

## Challenge the grader

Write down the decision a result could change. Give the grader a plausible incomplete answer and a valid alternative that proves the same facts. Record both verdicts and what evidence accounts for each. If the incomplete answer passes, narrow the claim or repair the grader before spending on client runs. When both arms consistently pass, keep the case for regression coverage and use a held-out task with room for improvement to compare capability.

For example, the original runner task accepted a helper name as a workflow trace. The current trace evidence grader can be challenged with an exact citation of the helper name, then with full evidence for construction and persistence delivered in different groupings. Run the [focused regression](../../tests/test_birthday_house_trace.py) with `python3 -B -m unittest tests.test_birthday_house_trace.ProjectorTraceTests.test_artifact_trace_requires_construction_and_persistence`. This checks source coverage. A client study also needs to grade the facts in the final answer. For related evaluation guidance see the [grader](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/skill-creator/agents/grader.md) and [results analyzer](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/skill-creator/agents/analyzer.md).

## Score and decide

- **Grounded success** requires all required answer facts with supporting current source and no unsupported material claim. Score abstentions separately. Identify acceptable alternate paths before blind review of disputed results.
- **Retrieval quality** includes recall of required evidence within 512, 2,048 and 8,192 returned tokens, first relevant rank, and complete evidence-set coverage. A multi-hop task needs all required evidence.
- **Context cost** includes serialized tool schemas once per fresh session, arguments, every result, retries, fallback reads and final answer. Use one pinned tokenizer for portable transcript counts. Record native model usage including cached input separately where available. Mark unavailable counters unknown. Summing visible text does not measure repeated model input.
- **System cost** includes cold time to first correct answer, warm query latency, edit-to-visible latency, peak memory and index bytes. Record hardware, corpus size and index state. Report median and range for small samples. Use p95 only on a larger repeated query set with its sample count.
- **Decision rule** compares paired tasks at equal quality. Publish success for all attempts, budget exhaustion and failures, and median token difference on jointly correct tasks. Advance exact retrieval only with zero wrong-source or cross-worktree results on the acceptance fixture and a successful cited answer from a fresh Codex CLI session. Adopt a ranking change only if held-out evidence coverage improves at a fixed budget or tokens fall at matched success, with regressions and operating costs reviewed. An inconclusive comparison keeps the simpler design.

Milestone zero produces the corpus manifest, executable scorer, baseline transcripts and first per-task report locally. The initial report establishes realistic numerical latency and savings targets for the next milestone. The [Rust pilot](../../benchmarks/nemlig-refactor/README.md) records one pair per client. General performance claims require repeated held-out trials at matched quality.

### Cost per grounded success

For each condition publish attempts, fully grounded successes, factual accuracy, citation validity, required evidence coverage and output-format compliance. Keep the historical strict verdict alongside those components. For tokens and elapsed time, divide the sum across all attempts (including failed attempts) by the grounded-success count. With zero successes report the denominator and leave the ratio undefined. Keep unavailable counters unknown. Report paired differences among jointly correct attempts separately. Slice by directed use, ordinary unprompted use, checkout revision and pre/post-edit condition. Compare native Codex and Astrograph on identical tasks and include JCodeMunch or Semble where the operation is supported. [Evaluation issue](https://github.com/mortenbroesby/astrograph/issues/225)

## Permanent competitive qualification

Schedule new competitor runs after scoped implementation. Preserve source, regression and independent review gates for implementation. Use the existing [benchmark catalogue](../../benchmarks/README.md), pinned-source fixtures and grounded-session scorer. Run ordinary shell with other retrieval products disabled, Astrograph MCP, Astrograph CLI and pinned jCodeMunch on identical tasks. For each enabled product, separate natural availability from directed use. Match the routing instructions within each treatment and count any skill input. Publish shell fallbacks in their original arm. Separate unsupported tasks, capability errors and observed non-use.

Freeze independent source labels, supported scope, correct abstentions, exact original and edited revisions, hardware, client, resolved model/settings, permissions, byte budgets and order before dispatch. Include held-out repositories, repeated fresh sessions and counterbalanced order. Measure cold startup and indexing, warm query, edit/refresh latency, peak RSS and disk bytes separately. Label per-task tool precision/recall, exact citations and complete evidence independently of model-visible payload and end-to-end session outcomes.

Before reserving a scored slot, capture each actual assembled first request on a no-inference loopback and apply the same complete checks used for trace acceptance. Compare against independently reviewed context, offers and launch conditions. A tool digest and the final question alone missed [ambient instructions in all four attempts](../../benchmarks/zustand-heldout/focused-tool-offer/results.md). Stop on missing evidence or drift. Keep invalid runs in the cost ledger with their reason and exclude them from product comparisons. A valid run with an incorrect patch, omitted citation or no tool use stays in its assigned arm.

For coding tasks, freeze the user's requested change and executable positive and negative checks before dispatch. Record patch correctness, test result and grounded source justification per attempt. Report every scheduled slot, failures/retries/fallbacks, natural tool selection, complete-answer rate, total input/output and elapsed time. Apply the all-attempt cost rule above and compare matched tasks at equal quality. Retain historical measurements, transport failures and unknown counters when configurations change.
