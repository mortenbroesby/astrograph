# Nemlig refactor discovery

Evaluate a developer asking an agent to investigate the architectural boundary between application-specific and shared frontend code. The question is exploratory. Recommendations to share, defer extraction or retain app-local ownership are all admissible when supported by current callers and source evidence.

## Frozen trial

- Corpus: [Everyday Assistants at 0780dc2d](https://github.com/mortenbroesby/everyday-assistants/tree/0780dc2d357f7c09751db156f3fdbbc922b42edb). Export tracked files with `git archive` into a temporary directory. Both clients receive that exact tree. Neither trial requires a Nemlig account or a live provider call.
- Prompt in every session: “Can we simplify how Nemlig handles product selection? Find what belongs in shared code and what needs to stay Nemlig-specific. Answer concisely with repository-relative file:line citations. Use only local repository source and product documentation; do not consult agent instructions, skills, hooks, plugins, host files, network services, or other repositories.”
- Quality: independently check the [frozen rubric](rubric.md) against the pinned corpus. Grade four architectural dimensions and their citation support separately. Retain material contradictions and near misses. A cost comparison at matched quality needs the underlying quality scores.
- Conditions: one fresh native session per client without Astrograph, then one with the local prototype available. Keep the client’s ordinary read tools. Give no in-prompt instruction to use the prototype. Record tool adoption separately. A session that ignores the server measures discoverability and tool overhead but cannot establish retrieval effectiveness.
- Cost: report each CLI's native input, cached-input and output counters separately. Never add Codex cached input to its reported total input. Maintain provider-specific accounting for Copilot. Report elapsed seconds and tool calls. First priority is fewer tokens at a correct answer; elapsed time is a close second.
- Study limits: a single pair per CLI on one public checkout, fixed baseline-first order, provider-side caching and model variation. Generalization to other frontend monorepos, .NET or the Copilot app needs separate trials. Refactor discovery does not authorize editing Everyday Assistants.

## First paired trial

| Client and condition | Architecture / 4 | Citation support / 4 | Search calls via Astrograph | All tool calls | Seconds |
| --- | ---: | ---: | ---: | ---: | ---: |
| Codex baseline | 2 | 3 | 0 | 5 | 55.91 |
| Codex with server configured | 2 | 3 | 0 | 7 | 55.33 |
| Copilot baseline | 4 | 4 | 0 | 35 | 107.54 |
| Copilot with server configured | 4 | 4 | 1 | 33 | 85.23 |

Copilot successfully called the server once without prompting. Both Copilot answers passed the frozen rubric. Its reported cache-read tokens fell from 170,430 to 122,477, cache-write from 44,902 to 33,078 and output from 5,098 to 3,588. The separate input counter was 24 in both runs. A single baseline-first pair cannot establish a speed or cost improvement.

Codex used shell commands throughout. Its answers identified plausible boundaries but lacked cited consumer evidence and actionable migration criteria. Both missed the quality gate. The comparison provides no evidence of retrieval effectiveness in Codex. The trace does not establish whether Codex saw the tool description.

[Trial evidence](trial.json) contains anonymized-path command arguments, original answers, native usage counters and independent scores. The scorer received four shuffled answers, the frozen rubric and a read-only checkout in a fresh Copilot CLI session. No client or condition labels were supplied. This was one model judge. Earlier exploratory behavior runs and refactor runs with different instruction boundaries are excluded.

To reproduce, export the pinned commit into an empty directory, set the working directory to that export, and build the prototype with `cargo build --locked --release`. In each recorded argument vector replace `$TRIAL_ROOT` with the absolute trial directory and `$ASTROGRAPH` with the release binary path. Create the named per-session output directory first. Use separate fresh sessions with auto-update disabled, ripgrep on PATH, an isolated Copilot configuration, and Copilot MCP tool caching disabled. The measured macOS executable had SHA-256 `ce50133c3ddbb383e3117e4365db4e2bc14aa963b09d683ca975bab4dec322e6`; the subsequent lint fix preserved the supported protocol versions.

Next experiment: use a separate diagnostic session to establish whether Codex can list and call the configured tool. Then repeat unprompted with held-out refactor questions, counterbalanced order and fixed model versions where supported.

For the held-out thumbnail reuse question, see the [adoption comparison](image-refactor/README.md).
