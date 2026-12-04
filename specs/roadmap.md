# From a local checkout to a cited answer

## Product goal

An agent should be able to explain an unfamiliar behavior, trace it across files, and cite the current source for each step. The next milestone is to establish whether agents using Astrograph reach grounded answers more efficiently than agents using their ordinary tools. Astrograph supplies evidence from one local checkout within the caller’s response budget.

The first release targets frontend TypeScript and React in Codex CLI. Repository hosting, automated edits and organization-wide search are outside its scope.

A daily-use example is “What happens when I press Down on the last row?” Starting with that question alone, the agent should locate the handler, follow the adapter to the state update, and let the developer inspect the source expression behind each step. If a target is selected at runtime, show where the trace stops. After the developer edits the import, repeating the question should follow the active worktree. [Proposed features and scope](../openspec/changes/trace-frontend-behavior/proposal.md)

See the [technical vision](architecture/README.md#technical-vision) for the retrieval operations and ownership behind this journey.

## Where we are

The Rust server can [search source](../src/search.rs), [find declarations](../src/declarations.rs), and [verify a selected declaration after an edit](../src/selection.rs). A [local index](../src/index.rs) reuses work across sessions.

Astrograph can now follow a TypeScript handler from its use site to a directly imported declaration. It checks which binding is active, including when a component parameter shadows the import. The remaining cross-file problem is getting from a developer’s question to a complete, cited answer in ordinary Codex. [Use-site navigation](https://github.com/mortenbroesby/astrograph/pull/425) · [Oxc binding results](../benchmarks/declaration-trial/oxc-bindings.md)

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

The matched Codex baseline completed 36 trials. None fully grounded the complete
trace, and none of nine unprompted sessions used Astrograph. Cost per grounded
answer is undefined. The next objective is a pass-capable evidence journey with
natural tool selection and lower all-attempt cost. [Matched trial](../benchmarks/frontend-lab/grounded-trace-pairs/results.md).

## Next retrieval decision

The bounded composition diagnostic recovered the same two bindings on both projector fixtures. The composed prototype delivered more bytes with the same number of retrieval operations. Defer a client composition trial and public operation pending new evidence. Improve answer completion and test natural adoption before another client composition comparison. [Diagnostic result](../engineering/backlog/224.md)

The CLI, MCP and shell preflight stopped before the cost comparison. The later held-out control trial narrowed the gap further. All four available Codex sessions searched Astrograph first and then used shell. None cited the complete chain from control to state. [Interface preflight](../benchmarks/native-cli-trial/README.md) · [Held-out controls](../benchmarks/frontend-lab/trace-held-out-controls/results.md)

**Next product decision.** The opt-in prototype reached the active implementation in scripted replay on all four known cases. In ordinary Codex, both Bass answers were fully cited, both Restart answers missed the hook return, and none qualified through a suggested continuation. Investigate where Codex lost the connection from the component to the active command and view, and why it changed or bypassed the offered calls. Fresh held-out evaluation and a matched cost comparison depend on first demonstrating that complete journey. [Trial result](https://github.com/mortenbroesby/astrograph/blob/f3c426b91c9b559b7d3c37c29931d5bb740ac345/benchmarks/frontend-lab/control-source-continuation/README.md) · [Qualification checklist](../engineering/backlog/225.md#verified-result-and-remaining-decisions)

The strategic intakes [#314](https://github.com/mortenbroesby/astrograph/issues/314) and [#354](https://github.com/mortenbroesby/astrograph/issues/354) share this outcome. Broader resolution follows a demonstrated gap in the supported syntax. [Binding infrastructure](../engineering/backlog/231.md)
