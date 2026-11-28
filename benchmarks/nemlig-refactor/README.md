# Nemlig refactor discovery

Evaluate a developer asking an agent to investigate the architectural boundary between application-specific and shared frontend code. The question is exploratory. Recommendations to share, defer extraction or retain app-local ownership are all admissible when supported by current callers and source evidence.

## Frozen trial

- Corpus: [Everyday Assistants at 0780dc2d](https://github.com/mortenbroesby/everyday-assistants/tree/0780dc2d357f7c09751db156f3fdbbc922b42edb). Export tracked files with `git archive` into a temporary directory. Both clients receive that exact tree. Neither trial requires a Nemlig account or a live provider call.
- Prompt in every session: “Can we simplify how Nemlig handles product selection? Find what belongs in shared code and what needs to stay Nemlig-specific. Answer concisely with repository-relative file:line citations. Use only local repository source and product documentation; do not consult agent instructions, skills, hooks, plugins, host files, network services, or other repositories.”
- Quality: independently check the [frozen rubric](rubric.md) against the pinned corpus. Grade four architectural dimensions and their citation support separately. Retain material contradictions and near misses. A cost comparison at matched quality needs the underlying quality scores.
- Conditions: one fresh native session per client without Astrograph, then one with the local prototype available. Keep the client’s ordinary read tools. Give no in-prompt instruction to use the prototype. Record tool adoption separately. A session that ignores the server measures discoverability and tool overhead but cannot establish retrieval effectiveness.
- Cost: report each CLI's native input, cached-input and output counters separately. Never add Codex cached input to its reported total input. Maintain provider-specific accounting for Copilot. Report elapsed seconds and tool calls. First priority is fewer tokens at a correct answer; elapsed time is a close second.
- Study limits: a single pair per CLI on one public checkout, fixed baseline-first order, provider-side caching and model variation. Generalization to other frontend monorepos, .NET or the Copilot app needs separate trials. Refactor discovery does not authorize editing Everyday Assistants.
