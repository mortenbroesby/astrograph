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

The [performance measurement roadmap](../engineering/backlog/238.md#performance-measurement-roadmap) takes repeated use from a current-release baseline to a calibrated PR comparison and a held-out agent study. The [index and cache lifecycle epic](../engineering/backlog/238.md#index-and-cache-lifecycle-epic) tracks warm lookup cost, freshness after edits, and the cache default for each retrieval mode.

## Current delivery priority

Astrograph 2.0.0 shipped through npm and GitHub Releases. Clean public npm installations passed on Apple Silicon and Intel Macs, including stdio source retrieval. [Deployment receipt](../engineering/backlog/304.md#verified-delivery)

Installed tool discovery and directed invocation passed in [#327](https://github.com/mortenbroesby/astrograph/pull/327). The complete scripted projector trace passed on the original and edited worktrees in [#335](https://github.com/mortenbroesby/astrograph/pull/335).

The matched Codex baseline completed 36 trials. None fully grounded the complete
trace, and none of nine unprompted sessions used Astrograph. Cost per grounded
answer is undefined. The next objective is a pass-capable evidence journey with
natural tool selection and lower all-attempt cost. [Matched trial](../benchmarks/frontend-lab/grounded-trace-pairs/results.md).

## Next traversal priority

Prioritize jCodeMunch-compatible navigation. Begin with the question “Who directly calls this declaration?” Match the selected symbol, direction and depth, then compare the reported callers and call-site lines against current source. A small Express probe found that checking the callee binding distinguished two real calls from two same-name property calls. Qualify this on unseen cases and edited worktrees before expanding to multiple hops. Track client request/response compatibility separately from answer quality. [Ranked work](../engineering/BACKLOG.md#priority-index) · [Pilot and decision criteria](../engineering/backlog/174.md#direct-caller-traversal)

### Current traversal work

| Track | Developer question | Current work |
| --- | --- | --- |
| A · Compatibility | Can a jCodeMunch client ask Astrograph for the direct callers of a selected declaration? | Use the same public request and check the response fields the client consumes. This is the acceptance test for B. |
| B · Caller accuracy | Which functions actually call this declaration, including through a simple alias? | Start here. Resolve the callee binding, verify each call site against current source and count missed and spurious callers. [Implementation contract](../openspec/changes/qualify-direct-caller-parity/tasks.md) |
| C · Traversal after an edit | Which connections in this call chain appeared, disappeared or changed destination? | Run an independent experiment on original and edited source in parallel with B. Show both sides of each changed connection and test an edit that only moves lines. [Experiment scope](../engineering/backlog/174.md#call-chain-changes-after-an-edit) |

## Next retrieval decision

The bounded composition diagnostic recovered the same two bindings on both projector fixtures. The composed prototype delivered more bytes with the same number of retrieval operations. Defer a client composition trial and public operation pending new evidence. Improve answer completion and test natural adoption before another client composition comparison. [Diagnostic result](../engineering/backlog/224.md)

The CLI, MCP and shell preflight stopped before the cost comparison. The later held-out control trial narrowed the gap further. All four available Codex sessions searched Astrograph first and then used shell. None cited the complete chain from control to state. [Interface preflight](../benchmarks/native-cli-trial/README.md) · [Held-out controls](../benchmarks/frontend-lab/trace-held-out-controls/results.md)

**Downstream answer-quality check.** Both ordinary Codex sessions recovered from the excessive search limit on their next call. The ordinary Bass answer cited all five material facts. Restart received the active hook return at line 116, yet both its ordinary and directed answers omitted that connection and missed supporting lines for the button and input release. Investigate how the recovered source is presented and test whether ordinary Codex cites the complete Restart chain. Keep the prototype opt-in and qualify the known cases before a held-out cost comparison. [Handler recovery results](../benchmarks/frontend-lab/control-source-continuation/limit-recovery.md) · [Ranked work](../engineering/BACKLOG.md#priority-index)

The strategic intakes [#314](https://github.com/mortenbroesby/astrograph/issues/314) and [#354](https://github.com/mortenbroesby/astrograph/issues/354) share this outcome. Broader resolution follows a demonstrated gap in the supported syntax. [Binding infrastructure](../engineering/backlog/231.md)
