# Developing Astrograph

## Pick the work

- Use the [delivery records](engineering/controller.md#delivery-records) to locate priority, behavior, permission, ownership and evidence. Work one pinned approved contract per linked worktree. Honor owner holds.
- Follow the [engineering task skill](.agents/skills/engineering-task/SKILL.md). Codex can use the [planner](.codex/agents/planner.toml), [implementer](.codex/agents/implementer.toml) and [verifier](.codex/agents/verifier.toml) for their assigned roles. In Copilot, use the same skill and a fresh read-only verifier.
- Use [OpenSpec](openspec/README.md) for capability changes. For behavior search use [Semble](.agents/instructions/semble-search.md). For callers and impact use [JCodeMunch](.agents/skills/jcodemunch-routing/SKILL.md). Follow each benchmark's retrieval and indexing protocol.
- For competitor questions, start with the [comparison library](comparisons/README.md). Maintain one capability comparison there. Link to it from plans and backlog items. Reuse versioned observations and original cases. Reinvestigate only a specific gap or a changed claim, or when the benchmark protocol requires a new run.
- Read the [clean-room instructions](.agents/instructions/clean-room.md) before studying another product or importing external assets, fixtures, or excerpts.

## Coordinate and deliver

- Check the controller ledger, live main and relevant PRs before claiming or resuming. Recheck overlap before opening a PR. Agree on one owner and credit reused work. Confirm with the owner before taking over a stale claim.
- Check the process and [reconcile the existing delivery](engineering/controller.md#diagnose-a-blocker) before retrying. Keep the goal, claim, worktree and PR through interruptions or new requests unless the owner cancels or replaces them. Record dependencies in the existing handoff.
- Update the existing record when ownership, evidence, dependencies or decisions change. Give the outcome, evidence link, remaining gap and next owner or resume condition. Contact an affected sibling directly and confirm handoff acceptance on the claim.
- Update the confirmed open delivery PR before handoff. Create a draft for unfinished work once checks establish that the delivery has no PR. Use the [template](.github/pull_request_template.md), validate with `python3 -B engineering/pr_body.py BODY.md`, pass `--body-file BODY.md`, and read back the description after edits.
- Own the PR through confirmed merge and integration. Resolve feedback and conflicts and follow the [controller delivery sequence](engineering/controller.md#coordinate-linked-worktrees) before selecting work. For experiments, merge supported findings or close with the result.
- Recover routine delivery interruptions autonomously when the approved direction, scope and verification requirements still apply. Use the reviewed successor handoff for a superseded claim. Involve the owner for a product pivot, a materially different decision, or a consequential addition or removal of complexity.
- Keep deployment, permissions, irreversible actions and consequential architecture with the owner. Ask for the specific decision and resume the same PR afterward. Record missing evidence and real friction.
- Put confidence, material assumptions, evidence and the strongest counterexample in the PR. Update that assessment when the candidate or evidence changes. Link it from the handoff.

## Design and verification

- Ground claims in source, official documentation or a reproducible check. State what remains unknown and how to verify it.
- Reuse repository, standard library or installed functionality first. For substantial design choices, consider established libraries and record the decisive tradeoff.
- Keep standing instructions reusable. Fix stale guidance in the relevant skill or here and record the motivating case in its PR or task.
- For Rust design use the [Rust review skill](.agents/skills/rust-development-review/SKILL.md). For retrieval and indexing use the [source correctness skill](.agents/skills/astrograph-source-correctness/SKILL.md). Select the affected invariant in the [verification guide](docs/rust-verification.md) and run the [Rust checks](docs/development.md).
