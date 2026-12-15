# Measuring the cost of a correct answer

Run the baseline before choosing a parser, storage engine or model. Maintain two suites. A deterministic replay measures retrieval against labeled source evidence. A client study first asks Codex CLI to answer the labeled questions with citations. A hit in the replay is useful even when the client study shows the agent could not turn it into an answer.

## When is a behavior verified?

Use this checklist for directed comparisons where a developer needs evidence
about a tool's behavior. See the [edited-source example](../../benchmarks/comparators/parcel-refresh.md)
for a runnable check and the distinction between indexed and current source.

1. **State the claim before the run.** Name the developer action, checkout,
   required facts, allowed alternatives, refusals, recovery steps and budget.
   Write down a plausible result that would overturn the recommendation.
2. **Separate observation from implementation.** Follow the
   [clean-room rules](../../.agents/instructions/clean-room.md). Pin the public
   reference and installed version separately. Record fixture rights and limit
   actual tool access. Keep raw captures private. Hand off only the conditions,
   observable behavior, unknowns and independently written requirements.
3. **Establish truth independently.** Label source bytes, coordinates, owners
   and exclusions before grading. Bind each result to its checkout and edit.
   A tool's confidence or freshness label is itself an observation.
4. **Control the sequence.** Start isolated. Record requests, complete replies,
   failures, preparation, waits and follow-ups through the first correct answer.
   Change one condition at a time. Separate ordinary use from forced recovery.
5. **Try to fool the check.** Accept a known correct answer and valid alternatives.
   Reject a plausible decoy, stale bytes, wrong checkout and shifted span.
   Missing required evidence stays unverified. A false pass invalidates the check.
6. **Repeat and review.** For a deterministic pilot repeat each condition in
   at least two fresh environments. Retain failures. Have a second reader check
   the labels, sequence and counterexamples. Resolve contradictions or narrow
   the claim. Use unseen cases before generalizing.
7. **Record three verdicts.** Can a reviewer confirm the observation? Did the
   developer get every required fact within budget? Does Astrograph need a
   change? A reproducible stale result can pass the first and fail the second.
   Adopt only for a demonstrated gap or measured saving at equal quality.
   Otherwise retain or name the missing test. A product fix still needs a
   public regression, independent review, exact-head CI and installed replay
   after integration.

This adapts the separation of hypotheses, findings and open questions in
[Craft Anything's investigation tools](https://github.com/storytold/craft-anything/blob/d7eb8884efb6ffda552cbd171697ef12753a65de/docs/tools.md).
Its [tool restrictions](https://github.com/storytold/craft-anything/blob/d7eb8884efb6ffda552cbd171697ef12753a65de/README.md#clean-room-or-deep)
do not establish the permissions of the surrounding session. Its
[validation report](https://github.com/storytold/craft-anything/blob/d7eb8884efb6ffda552cbd171697ef12753a65de/docs/STATUS.md#L974-L995)
allows readiness with outstanding comparisons. Here an unresolved required
fact blocks the corresponding claim.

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
