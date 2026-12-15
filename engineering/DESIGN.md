# Engineering environment

The developer harness serves the benchmark-first Rust roadmap. Product retrieval quality and engineering throughput have different inputs, owners and measurements. Start a session from the task contract and exact revision, then open linked evidence on demand.

## Developer-agent system

The human owner approves the outcome. The coordinator selects an eligible contract and reserves its scope. The implementer returns a candidate to the coordinator. A fresh verifier evaluates the candidate against the frozen criteria. The coordinator checks the exact PR head, records integration and returns to the priority index. On failure it records the attempt and either revises within budget or hands the decision to the owner. [Controller procedure](controller.md) · [Illustrated role guide](../docs/agent-workflow.md)

| Layer | Interface and evidence | Current limit |
| --- | --- | --- |
| Vision and strategy | Owner sets outcomes in the [roadmap](../specs/roadmap.md). Coordinator orders eligible work in the [priority index](BACKLOG.md#priority-index). | Strategic changes require owner judgment. |
| Contract | Planner proposes scope, dependencies and observable acceptance in the [queue](tasks.json). Controller pins the approved contract. | Queue eligibility alone establishes no delivery result. |
| Orchestration | Controller reserves work across linked worktrees and records integration. [Delivery and recovery receipts](BACKLOG.md#delivery-and-recovery--167) | Separate clones coordinate through GitHub. |
| Role composition | [Native role files](../.codex/agents/) and [task skill](../.agents/skills/engineering-task/SKILL.md) define responsibilities. | A separate factory service is unnecessary for these roles. |
| Execution harness | [Controller](controller.md) launches bounded attempts in the assigned worktree with role-specific sandbox permissions. | Full-access workers require trusted supervision. |
| Context and retrieval | [Agent instructions](../AGENTS.md) route agents to pinned specs, source and caller searches. | Routing instructions alone do not demonstrate natural adoption. |
| Memory | Controller ledger preserves claim and attempt history. Git and PRs preserve evidence and handoff. [Recovery rehearsal](SESSION.md#disposable-controller-recovery-rehearsal) | An interrupted session must reconcile the live claim and remote PR. |
| Gates | Trusted controller checks frozen criteria, independent verdict and exact-head CI before integration. [Verified handoff](backlog/414.md#evidence-audit-on-2-december-2026) | Missing required evidence blocks advancement. |
| Learning | [Friction records](../.friction/README.md) connect observed failures to fixes. The [archive extraction regression](../.friction/archived/2026-11-28-full-corpus-export.md) checked 693 source paths. | A fixture establishes the repair. Its effect on agent performance needs a separate trial. |
| Evaluation | [Harness evaluation](evaluation.md) tracks engineering outcomes. The [product protocol](../specs/implementation/benchmarks.md) evaluates developer journeys. | Repeatable evidence for broader autonomy remains open. |

## Audit and design choices

| Observed source | Reuse or decision |
| --- | --- |
| [Astrograph at bootstrap](https://github.com/mortenbroesby/astrograph/tree/951e53c) | Eleven Markdown files, no runtime, agent instructions, hooks or CI. The roadmap and its product benchmarks already specify progressive retrieval, exact source and honest token accounting. Preserve them. Issue 167 was the sole open issue at inspection. |
| [Original Astrograph](https://github.com/mortenbroesby/astrograph/tree/2da8774) | Reuse source as pinned benchmark evidence and use exact-head verification. Its TypeScript packaging, daemon and release gates belonged to the retired implementation. |
| [Everyday Assistants](https://github.com/mortenbroesby/everyday-assistants/tree/efae1e840d6b9cd1cba4a06683a007a4c0eca146/.friction) | Adopt its dated, sanitized active/archive ledger and advisory Stop/Interrupt reminder. The reminder reads bounded event input, never writes a finding or blocks stopping. |
| [agent-distro](https://github.com/mortenbroesby/agent-distro/tree/30ef422b119ecb4b2ba0a33c2350cbe17ade0d51/plugins/agent-distro) | Its handoff skill packages scope, evidence, gaps and next action. Use that format across clients. No project runtime dependency is needed. |
| [agentic-workflow-kit](https://github.com/mortenbroesby/agentic-workflow-kit/tree/572de7cd1c1b9782c4c152d2be04f7744f4124d3) | Native hooks and focused CI triage are portable patterns. The TypeScript hook runtime would add bootstrap cost. Start with explicit Copilot handoffs and local CI evidence. |
| [codex-kaizen](https://github.com/mortenbroesby/codex-kaizen/tree/303c552c0415e70f5aab02ae4b67064b40b185ca) | Existing personal retrospective tooling owns multi-project activity synthesis. Keep project observations and comparable before/after trials here. No second scheduler or transcript database. |

## Evidence behind the architecture

OpenAI's published team experience supports repository-local knowledge, scoped instructions and mechanical checks. Anthropic's long-session experiments found incremental commits and explicit progress useful across context resets. These are reported outcomes in those teams' settings. Treat any productivity gain here as a hypothesis. [OpenAI harness engineering](https://openai.com/index/harness-engineering/) · [Anthropic long-running harnesses](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents)

Native Codex role definitions supply scoped instructions. The runner sets the sandbox separately for each native process. Separate the implementing context from the verifier. Use a planner for ambiguous decomposition and a researcher only when evidence is missing. Architecture and improvement reviews can use the same read-only role. Measure duplicated context and extra calls before delegating more broadly. [Codex subagents](https://developers.openai.com/codex/subagents/)

LangGraph describes persistent checkpoints and replay. Vercel documents durable workflow steps. Both establish available mechanisms. Our current workload is sequential and repository-local. An atomic ledger and process lock in the shared Git directory for claims, immutable commits for artifacts, and a draft PR for remote handoff avoid operating another service. Revisit hosted orchestration if multiple machines must atomically claim the same work. [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence) · [Vercel Workflows](https://vercel.com/docs/workflows)

Use repeated trials and separate deterministic outcome checks from subjective judgments. Preserve failures and score actual results independently of agent prose. Comparable trials, model pinning and held-out tasks are required before claiming behavioral improvement. [Anthropic evaluation guidance](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) · [Product benchmark protocol](../specs/implementation/benchmarks.md)

A separate evaluator with explicit criteria is an experiment Anthropic reports using for long-running application development. Use it here for the frozen candidate. Its verdict remains one input alongside deterministic checks and GitHub provenance. Retrieve the task contract, linked specifications and small source ranges first. Load deeper evidence only when it settles an open question. Skills keep procedures discoverable with short metadata. [Harness design experiments](https://www.anthropic.com/research/harness-design-long-running-apps) · [Context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) · [Codex skills](https://developers.openai.com/codex/skills/)

## Trust and quality gates

The owner approves vision, consequential design and authorization. Planning converts a milestone to a bounded dependency-ordered contract with paths, preconditions, measurable acceptance and limits before execution. A runner binds work to a worktree and a revision. The implementer supplies a candidate. A separate verifier checks the candidate from a clean checkout and records evidence. A draft PR preserves the remote handoff. The controller squash-merges the independently verified commit after exact-head CI passes and records the merged PR before selecting more work.

| When | Required evidence |
| --- | --- |
| Every candidate | Clean exact SHA, scoped diff, git diff --check, test discovery including runner recovery and intentional failure cases, independent spec/architecture/security review, draft PR and CI checkout of its head SHA. CI has read-only contents, no credentials persisted and concurrency cancellation. The verify job has a ten-minute limit for the full gate. |
| Verification changes | Base-owned path classification and separate review of acceptance, fixtures, tests, runner, role policies and CI. Bootstrapping the verifier is a trust decision. A passing candidate-owned workflow alone cannot attest its own integrity. Required checks, protected workflows and reviewer enforcement need owner authorization. |
| Stage 0 | Pinned inputs, independent labels, deterministic replay, wrong citation rejection, native-client outcomes, fallback/retry cost where observable. Unavailable client usage counters stay unknown. |
| Stage 1 onward | Pin Rust toolchain. Require cargo fmt --check, clippy with warnings denied, build, unit/integration tests and source identity, stale-handle and worktree isolation fixtures. Test signatures, exact bytes, partial coverage and reproducible benchmark reports at the API boundary. |
| Milestones and packaging | Replay held-out tasks and explain deltas in success, latency, tokens and memory. Review dependency/security changes. For packaging, verify the same artifact in fresh Codex and Copilot sessions. |

Local hooks provide reminders at interruption and completion. Git captures commit history, push publishes review artifacts and CI exercises a fresh environment. Installing machine-wide commit/push hooks would add permission and recovery costs. Direct CLI and CI checks remain available if native hooks are disabled.

A runtime budget bounds an attempt. Financial/account limits are provider-owned. Treat unobservable spend as unknown. An explicit monetary ceiling requires a verified provider limit before execution. A worktree scopes edits but does not isolate credentials. Use the native sandbox, avoid external app actions during implementation, and run candidate code in the read-only-token CI job. Never execute untrusted candidate code in a privileged base workflow.

## Evaluation and progressive autonomy

For each comparable harness task record contract and model, candidate, first attempt success, accepted criteria, total attempts, tool calls, elapsed time, interventions and regressions. Report unavailable token/cost fields explicitly. Count abandoned tasks in completion-rate denominators. Report cost per successful task across all attempts if billing data exists. Compare interventions and recurrence by task family. Track product citations and recall separately under the product protocol.

| Level | Proposed advancement gate requiring owner sign-off |
| --- | --- |
| 0 human-directed | One reviewed, reproducible contract and baseline. |
| 1 approved task | One bounded task passes trusted gates, independent review, interruption/restart and false-pass controls. |
| 2 eligible selection | Three sequential accepted tasks including a dependency and interrupted attempt, zero duplicate claims. |
| 3 milestone | One milestone reaches its preregistered exit criteria across sessions without human task selection. |
| 4 vision-driven | Two approved visions produce independently accepted milestones and complete decision/escalation records. |
| 5 improvement | Two bounded improvements survive held-out repeat trials against a baseline with no critical gate regressions. |

These thresholds are proposal criteria. No authority increases automatically. Review friction at each milestone, choose a bounded experiment and link its outcome to the original observation. Remove a mechanism when its observed cost exceeds its benefit.

The November 28 follow-up audit confirmed that Agentic Workflow Kit is retired
and Codex Kaizen's personal scheduler is paused. Use the manual Kaizen review
at milestone boundaries. Everyday Assistants' reminder bounds event input and
tolerates malformed events. Keep in-task friction capture available when an
interruption prevents hook delivery.
[Kit status](https://github.com/mortenbroesby/agentic-workflow-kit/blob/572de7cd1c1b9782c4c152d2be04f7744f4124d3/README.md) ·
[Kaizen skill](https://github.com/mortenbroesby/codex-kaizen/blob/303c552c0415e70f5aab02ae4b67064b40b185ca/skills/kaizen/SKILL.md) ·
[Reminder implementation](https://github.com/mortenbroesby/everyday-assistants/blob/0780dc2d357f7c09751db156f3fdbbc922b42edb/.agents/hooks/friction-reminder.mjs)
