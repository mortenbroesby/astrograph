# Developing Astrograph

Start with the [roadmap](specs/roadmap.md), then open the selected contract in [the task queue](engineering/tasks.json). Use the [engineering task skill](.agents/skills/engineering-task/SKILL.md) for execution. Load only the linked specs, relevant friction, and code required for that contract.

The Rust roadmap owns product priorities. Work one approved contract at a time in a linked worktree. Codex can compose project roles from .codex/agents. In Copilot, open the task skill directly and use a fresh read-only review session for verification. Both clients use the same commands and evidence.

Keep merge, deployment, permission changes, irreversible operations and consequential architecture decisions with the owner. Report missing evidence before advancing. Record real friction when it occurs, including interrupted work.

For behavior described without a symbol, use [Semble](.agents/instructions/semble-search.md).
For callers, references and change impact, follow [JCodeMunch routing](.agents/skills/jcodemunch-routing/SKILL.md).
When running a retrieval benchmark, follow its specified tool and indexing protocol.
