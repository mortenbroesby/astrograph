## Context

The [edit-chain pilot](../../../benchmarks/jcodemunch-matched/edit-chain/README.md) shows `dispatch → checkout → charge` before an edit and `dispatch → checkout → reserve` after it. The current public caller tool resolves the individual edges through two requests and rejects depth two. The shifted fixture moves both call sites by two lines. Its source hashes are in the [pilot record](../../../benchmarks/jcodemunch-matched/edit-chain/results.json).

## Decisions

- Resolve both declaration selections against current checkout source. Reuse typed source identity, direct call edges and local import resolution from the hierarchy.
- Use a bounded breadth-first search over verified edges. Track visited declaration identities to handle cycles. Choose the shortest verified path within the supported search and order equal-length paths deterministically by source path and call offset.
- Share analysis and freshness checks across the request. Reuse parsed file evidence within the query so additional hops avoid repeating the workspace scan.
- Keep exact file, line and byte spans for each call and its endpoints. Preserve an explicit incomplete result when the byte budget cannot carry a complete path.
- Keep existing direct calls, references and source-range results intact. Include the CLI, MCP registry, installed launcher and frozen discovery schema in the implementation scope.

## Source oracles

On the original, edited and shifted pilot sources, select `dispatch` and the labelled terminal declaration. Check call lines 12 and 9 before and after the edit, and lines 14 and 11 after the header shift.

In the original linked-worktree fixture, `src/dispatch.ts:2` calls `checkout`, which calls `pay` at `src/checkout.ts:5`. The latter resolves to `src/primary.ts::charge#function`. The edited import resolves it to the byte-identical declaration in `src/alternate.ts`. The guarded call at `src/checkout.ts:4` returns to `dispatch`, exercising cycle handling. Use the existing depth-one tool to verify each expected edge independently, then check the single path request against those exact labels.

## Scope

The initial path uses the existing supported JavaScript and TypeScript direct-call subset with a small explicit maximum depth. Dynamic execution, runtime conditions, change-diff presentation and transitive repository impact remain separate capabilities.
