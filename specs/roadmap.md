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

The [performance measurement roadmap](../engineering/backlog/238.md#performance-measurement-roadmap) takes repeated use from a current-release baseline to a calibrated PR comparison and a held-out agent study.

## Current delivery priority

Astrograph 2.0.0 shipped through npm and GitHub Releases. Clean public npm installations passed on Apple Silicon and Intel Macs, including stdio source retrieval. [Deployment receipt](../engineering/backlog/304.md#verified-delivery)

Installed tool discovery and directed invocation passed in [#327](https://github.com/mortenbroesby/astrograph/pull/327). The complete scripted projector trace passed on the original and edited worktrees in [#335](https://github.com/mortenbroesby/astrograph/pull/335).

**P0 is natural Codex adoption and grounded success.** Finish the prospective citation calibration, then run the existing order-balanced shell-only, Astrograph-available and directed trials. Preserve failed attempts, zero tool use and shell fallbacks. Score answers against the independent labels before comparing cost. [Ranked backlog](../engineering/BACKLOG.md#priority-index)

## Next retrieval decision

Use the measured source gaps, repeated calls and agent choices to select the first interface experiment. Compare the official Rust MCP SDK against current stdio behavior, one-shot CLI retrieval against shell and persistent MCP, and one bounded native traversal against individual calls. Schema optimization and additional client or platform coverage follow the baseline. [Local interface plan and decision criteria](architecture/agent-interfaces.md)
