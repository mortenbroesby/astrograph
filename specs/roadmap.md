# From a local checkout to a cited answer

## Product goal

An agent should be able to explain an unfamiliar behavior, trace it across files, and cite the current source for each step. Astrograph supplies that evidence from one local checkout within the caller’s response budget.

The first release targets frontend TypeScript and React in Codex CLI. Repository hosting, automated edits and organization-wide search are outside its scope.

A daily-use example is “What happens when I press Down on the last row?” Starting with that question alone, the agent should locate the handler, follow the adapter to the state update, and let the developer inspect the source expression behind each step. If a target is selected at runtime, show where the trace stops. After the developer edits the import, repeating the question should follow the active worktree. [Proposed features and scope](../openspec/changes/trace-frontend-behavior/proposal.md)

See the [technical vision](architecture/README.md#technical-vision) for the retrieval operations and ownership behind this journey.

## Where we are

The Rust server can [search source](../src/search.rs), [find declarations](../src/declarations.rs), and [verify a selected declaration after an edit](../src/selection.rs). A [local index](../src/index.rs) reuses work across sessions.

Cross-file discovery is still an open problem. On two pinned Frontend Lab questions, scripted searches found two of four required steps on one and all four on the other. Both initial native trials missed the citation requirements. Two subsequent Codex runs passed on Canvas TV. [Traversal results](../benchmarks/frontend-lab/README.md) · [Native repeats](../benchmarks/frontend-lab/native-repeat.md)

## Plan

| Milestone | Evidence needed to advance |
| --- | --- |
| Find the implementation from a description | On held-out questions, recover the relevant source within budget. Compare lexical and semantic search against the same labels. |
| Trace behavior across files | Starting without a filename, follow a selection from its handler to the state update. Cite each step, distinguish same-name declarations, and repeat after editing the update. |
| Make repeated use practical | Verify fresh evidence after edits and across worktrees. Measure cold starts, warm queries and memory use on larger checkouts. |

Throughout, require exact source bytes, worktree isolation and truthful reporting of incomplete coverage. Compare total tokens only among answers that pass correctness and citation checks, then compare elapsed time. Revisit Copilot portability after Codex passes the post-edit trace. Each additional language needs its own labeled corpus and acceptance results.

Use the [acceptance scenarios](implementation/acceptance.md) to design a trial and the [benchmark protocol](implementation/benchmarks.md) to score it. The [engineering backlog](../engineering/BACKLOG.md) tracks outstanding decisions and delivery evidence. The [task queue](../engineering/tasks.json) defines individual execution contracts.

## Current delivery priority

Finish staging the npm installer for Rust 2.0.0. This is the owner’s first public distribution channel. The exit check is a clean install that lets Codex search a separate checkout and return an exact citation on both supported Mac architectures. Public promotion is a separate owner decision. [Distribution acceptance](implementation/native-distribution.md)

When staging is blocked, advance eligible product work in disjoint paths. Resume staging as soon as its dependency integrates. Calibrate the grader before using revised whole-answer scores to choose optimizations. The [ranked backlog](../engineering/BACKLOG.md#priority-index) records the dependency and contract for each workstream.

## Next retrieval decision

The November 29 replay located both missing Canvas TV files in the first ten results. A developer can reach the right file yet miss the expression that explains it. The scoped follow-up now recovers those sites and their surrounding lines. The scripted replay reaches Canvas TV 4/4, and the ordinary Codex pilot chose shell reads. The public binding tool now follows the projector import to its current definition. Verify its discovery through the installed Codex launcher, then verify the complete projector trace before and after a worktree-local edit. Run repeated, order-balanced client trials against those independently labeled traces to measure tool choice, grounded success and cost. [Decision and delivery order](../engineering/BACKLOG.md#current-product-contracts)
