# Working on a behavior change

Use the tools below from the repository root with Node 22.20+ and npm. The repository launcher selects OpenSpec 2.2.0. Codex and other clients can run the same commands.

1. Choose a roadmap slice and create its folder with `engineering/openspec new change NAME`. Link the active change from its issue entry in the engineering backlog.
2. Run `engineering/openspec instructions proposal --change NAME` and repeat for specs, design and tasks as they become ready. Use the stock spec-driven schema. Describe the requirement delta, design choices and ordered, individually verifiable tasks.
3. Run `engineering/openspec status --change NAME` and `engineering/openspec validate --all --strict`. Planning is complete when all four artifacts exist. The engineering queue owns execution approval and dependencies. Reference the change from the contract’s specs list when promoting it.
4. Check tasks off as verification lands and link the evidence. After independent review and implementation merge, run `engineering/openspec archive NAME` with every task complete. Review the resulting capability spec and dated folder under `openspec/changes/archive/`. Update inbound links in the same archive PR, replace the issue’s completed checklist with the archive link and rerun validation.

The roadmap, architecture decisions and benchmark methodology live in [the existing specs](../specs/README.md). Accepted capability requirements live in `openspec/specs/`. While a new capability is proposed, its delta lives with the active change. Migrate requirements as their capabilities change. Earlier TypeScript change records remain available in the [historical archive](https://github.com/mortenbroesby/astrograph/tree/2da8774/openspec/changes/archive).
