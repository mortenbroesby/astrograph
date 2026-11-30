# Developing Astrograph

Start with the [roadmap](specs/roadmap.md), use the [priority index and selection rule](engineering/BACKLOG.md#priority-index) to identify the highest eligible work, then open the selected contract in [the task queue](engineering/tasks.json). Use the [engineering task skill](.agents/skills/engineering-task/SKILL.md) for execution. Load only the linked specs, relevant friction, and code required for that contract.

Use the [OpenSpec change workflow](openspec/README.md) for capability proposals, design, tasks and archival.

The Rust roadmap owns product priorities. Work one approved contract at a time in a linked worktree. Codex can compose project roles from .codex/agents. In Copilot, open the task skill directly and use a fresh read-only review session for verification. Both clients use the same commands and evidence.

Before reporting a finished change, including a benchmark or experiment, check for an open pull request on its branch. Update the existing PR or open a draft if none exists. Include the PR link in the handoff. For an experiment, state what the evidence supports. When the evidence is in, revise the PR to a change worth merging or close it with the findings.

Use the [pull request template](.github/pull_request_template.md) for the PR body, including when opening it through the CLI. Fill a local Markdown file, run `python3 -B engineering/pr_body.py BODY.md`, and pass the same file to `gh pr create --body-file BODY.md`. Check the submitted description again after edits. The hosted description check enforces the template structure. Reviewers assess whether the stated evidence supports the claims. The agent that opens a pull request owns it through confirmed merge. Monitor CI and reviews, address failures, feedback and conflicts, and mark the draft ready when its review prerequisites are met. If only the owner can clear a blocker, request the specific decision and resume the same PR when it arrives. Merge reviewed pull requests autonomously when every reported CI check passes on the exact head. Prefer a fresh read-only reviewer and squash with `--match-head-commit`. Verify GitHub reports the PR merged before selecting the next task. Keep deployment, permission changes, irreversible operations and consequential architecture decisions with the owner. Report missing evidence before advancing. Record real friction when it occurs, including interrupted work.

When a new request arrives during active work, keep the existing goal, claim, worktree and PR unless the owner explicitly cancels or replaces them. Record the new request and its dependency in the existing issue or handoff. Continue monitoring active checks and address failures through confirmed integration. After an interruption, check the live process, controller and GitHub state before resuming or retrying.

For behavior described without a symbol, use [Semble](.agents/instructions/semble-search.md).
For callers, references and change impact, follow [JCodeMunch routing](.agents/skills/jcodemunch-routing/SKILL.md).
When running a retrieval benchmark, follow its specified tool and indexing protocol.

Read the [clean-room instructions](.agents/instructions/clean-room.md) before learning behavior from another product or bringing external assets, fixtures or source excerpts into Astrograph.

## Agent standups and handoffs

Before claiming or resuming a slice, check its controller record, relevant commits on main, and open or recently closed PRs covering the same behavior. Recheck for overlap before opening a PR. On a shared issue, identify the slice and its owning session. If two changes overlap, compare the user paths and evidence each covers, agree who carries the combined fix, and credit reused work. An old timestamp is a reason to check with the owner before taking over.

Update the existing issue, PR or handoff when ownership changes, a user-visible result is verified, a dependency clears, or a decision is needed. Read the shared record first and contact a sibling directly when they need to act. In a few sentences, give the outcome, where it was observed, the evidence link and any remaining acceptance gap. Name the owner of the next action. For a wait, say exactly what will let that owner resume. Record a handoff against the existing claim and confirm who accepts it.

For example, “The candidate launcher resolved both endpoints when Codex was asked to follow the import. Given the plain question, Codex used the shell. The launcher owner has the next check on the default installation.” Include the PR with the two runs so another session can inspect the distinction.

## Improve the guidance as you work

When a task reveals a missing step, stale advice or a clearer way to do the work, make the smallest useful edit while the example is fresh. Put repository-wide expectations here and task-specific procedures in the relevant skill. Replace or remove obsolete guidance. Keep owner decisions and verification requirements intact.

## Assess delivery against the vision

Before requesting review and again at handoff, state your confidence (0–100%) that the delivered change achieves the intended developer outcome for this slice. Give a brief rationale tied to the roadmap or spec, the observed behavior, and any missing acceptance evidence. Treat the percentage as a judgment. Required checks and independent review still apply.

Name material assumptions, how each was tested, and which remain open. Challenge the most consequential assumption with a plausible counterexample: what observation would lower confidence or show that the implementation missed the vision? Record the result, or the smallest remaining check. Update the PR assessment when the candidate or evidence changes. Include the final assessment in the delivery summary.

## Ground decisions in evidence

Verify claims about behavior and tool capabilities against the relevant source, official documentation or a reproducible check. Distinguish an observed result from a proposal. When evidence is missing, say what is unknown and what would settle it.

Before designing a custom solution, check for an existing implementation in the repository, the standard library and installed dependencies. For a substantial, well-understood problem, investigate established libraries as well. In Rust, reusable packages are called crates and Cargo manages dependencies. For example, when a feature needs a state machine, examine an existing state-machine crate against the required transitions and error cases before building a general-purpose engine. Choose the approach that fits the actual problem. Record the decisive tradeoff in the change design, including compatibility, maintenance or dependency cost when material.

## Writing Rust

Use the [Rust development skill](.agents/skills/rust-development-review/SKILL.md) for design and review decisions and the [source correctness skill](.agents/skills/astrograph-source-correctness/SKILL.md) for retrieval and indexing changes. Select the affected invariant in the [verification guide](docs/rust-verification.md).

- Keep argument decoding, output and exit codes at the CLI boundary. Share retrieval logic across CLI and MCP boundaries. A retrieval function should return typed data or an error that either caller can handle.
- Borrow inputs for the duration of a call. Own data that must survive the call, such as an indexed snapshot. When the borrow checker objects, first identify who owns the data and how long it must live before introducing a clone or shared mutable state.
- Treat an unreadable file, invalid argument or stale source handle as an expected outcome. Propagate errors with `Result` and add the operation and path where they become known. Reserve `expect` for a program invariant you can explain. Document caller-visible errors and panic conditions on public APIs.
- Preserve source identity. Keep paths as `Path` or `PathBuf` through file access. Derive byte offsets and excerpts from the same source bytes. For a range bug, add the smallest fixture that fails on the old code and assert the exact returned bytes, including multibyte text or CRLF when relevant.
- Start with safe Rust. If a change needs `unsafe`, isolate it behind a safe interface and explain the invariant at each unsafe operation. Fix Clippy findings at their cause. For a justified local lint exception, use a narrowly scoped `#[expect(..., reason = "...")]` so a stale exception becomes visible.
- Test the observable contract at its boundary. For CLI behavior, run the built binary and check output and exit status. For a performance change, reproduce the hot path on a pinned input and compare before and after with retrieval correctness held fixed. Run the [Rust checks](docs/development.md) before submitting.

References: [PhotoCraft’s agent instructions](https://github.com/storytold/photocraft/blob/6f6225b73a17fddc6cc000411cbaa8cd672b77d8/AGENTS.md), [Rust API guidance on documenting failures](https://rust-lang.github.io/api-guidelines/documentation.html#c-failure), and Microsoft’s guidance on [lint exceptions](https://github.com/microsoft/rust-guidelines/blob/7583ec4ccd9604ba5b2f8669c9f0c89d159aa28e/src/guidelines/universal/M-LINT-OVERRIDE-EXPECT.md) and [hot paths](https://github.com/microsoft/rust-guidelines/blob/7583ec4ccd9604ba5b2f8669c9f0c89d159aa28e/src/guidelines/performance/M-HOTPATH.md).
