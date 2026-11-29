# From a local checkout to a cited answer

## Product goal

An agent should be able to explain an unfamiliar behavior, trace it across files, and cite the current source for each step. Astrograph supplies that evidence from one local checkout within the caller’s response budget.

The first release targets frontend TypeScript and React in Codex CLI. Repository hosting, automated edits and organization-wide search are outside its scope.

## Where we are

The Rust server can [search source](../src/search.rs), [find declarations](../src/declarations.rs), and [verify a selected declaration after an edit](../src/selection.rs). A [local index](../src/index.rs) reuses work across sessions.

Cross-file discovery is still an open problem. On two pinned Frontend Lab questions, scripted searches found two of four required steps on one and all four on the other. Both native client smoke trials missed the citation requirements. [Traversal results](../benchmarks/frontend-lab/README.md)

## Plan

| Milestone | Evidence needed to advance |
| --- | --- |
| Find the implementation from a description | On held-out questions, recover the relevant source within budget. Compare lexical and semantic search against the same labels. |
| Trace behavior across files | Starting without a filename, follow a selection from its handler to the state update. Cite each step, distinguish same-name declarations, and repeat after editing the update. |
| Make repeated use practical | Verify fresh evidence after edits and across worktrees. Measure cold starts, warm queries and memory use on larger checkouts. |

Throughout, require exact source bytes, worktree isolation and truthful reporting of incomplete coverage. Compare total tokens only among answers that pass correctness and citation checks, then compare elapsed time. Revisit Copilot portability after Codex passes the post-edit trace. Each additional language needs its own labeled corpus and acceptance results.

Use the [acceptance scenarios](implementation/acceptance.md) to design a trial and the [benchmark protocol](implementation/benchmarks.md) to score it. The [engineering backlog](../engineering/BACKLOG.md) tracks outstanding decisions and delivery evidence. The [task queue](../engineering/tasks.json) defines individual execution contracts.
