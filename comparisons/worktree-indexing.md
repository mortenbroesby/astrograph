# What should a new worktree inherit?

**15 December 2026 · Architecture investigation for [stories 1 and 2](../openspec/changes/index-verified-relationships/tasks.md).** Three agents open related checkouts. Can they reuse syntax and find uses after a save, without one agent seeing another's files?

**Decision to test.** Keep one pool of immutable file facts and compare two ways to construct a worktree's lookup tables. Rebuild them from current objects, or inherit a verified snapshot and replace only changed contributions. Use a pinned main snapshot as one possible starting point. Keep the simpler reconstruction path if inheritance fails to save end-to-end work. The product decision remains open.

## What the sources establish

- [Git objects](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects) identify content. Trees associate names with objects. [Branches](https://git-scm.com/book/en/v2/Git-Branching-Branches-in-a-Nutshell) can move. [Linked worktrees](https://git-scm.com/docs/git-worktree) share repository data while retaining checkout-specific state. A branch name cannot identify dirty files.
- Anthropic's [Redesigning source control at Anthropic](https://www.anthropic.com/research/redesigning-source-control) (13 October 2026, changesets, derived data and client caching) describes Scion. A change lists differences from its first parent and references immutable content. Secondary data can be computed from parent results, eagerly or on demand. A daemon shares cached objects on a machine. This is a published architecture reference. We did not operate Scion or measure its performance.
- [jCodeMunch indexing](jcodemunch/indexing.md) and [symbol identity](jcodemunch/identity.md) supply public behavior controls. Recheck live contents, exact owner and root. Neither experiment reveals the comparator's internal architecture.
- The [Astrograph probes](../openspec/changes/index-verified-relationships/worktree-reuse.md) measured current declaration reuse, concurrent preparation and a separate Tree-sitter occurrence prototype. Those results set the controls below.

## Four alternatives on real history

Use the prototype's extension and content keys and its eight-suffix roster. Export each revision with Git. Match the cached ordered key and payload digest to fresh extraction. Simulate independent stores by tracking which objects each policy can see. Count one extraction for a missing key. Retain objects through revert. Assume no eviction, resets, contention or shared uncommitted changes. Verify every effective path map against the full roster. These are deterministic counts from one trace per case, not measured production parses.

| Policy | What another agent inherits | Divergent history | Ten commits behind |
|---|---|---:|---:|
| Isolated | Nothing outside its worktree | 548 | 997 |
| Shared objects | Equal syntax records, rebuild view | 187 | 366 |
| Main plus private overlays | All objects in the pinned main snapshot, keep deviations private | 214 | 395 |
| Hybrid | Pinned view plus shared immutable objects for deviations too | 187 | 366 |

1. On [Frontend Lab](https://github.com/mortenbroesby/frontend-lab), prepare main, then open two independent worktrees on the same feature revision. Edit only the first by replacing the declaration spelling validateName with validateTest in turbo/generators/create-demo.mjs. Advance main, query the unchanged second worktree, then revert the edit.
2. For divergence use merge `7d515a00abb6baccca45f6c33ceacd0eec09e80b`, first parent as main and second as feature. The initial 172-file root and 181-file feature differ on 15 paths including a deletion. Advance main to the merge. Private overlays require 14 new objects in **each** child and another 13 at merge. Shared deviations require 14 once, then zero at merge. Both strategies pay for the single dirty edit.
3. For the lagging case use `1f7ac856af8054cdc1fedd9a9d54637fb2415771` as stationary main and its tenth first-parent ancestor as feature. The 336-file root and 332-file child differ on 41 paths including ten removals. Each worktree needs 41 override entries rather than a second complete manifest. Duplicated contents reduce the number of new syntax objects to 29.
4. **Challenge the moving reference.** As an additional stress case advance the divergent root directly to 1f7ac856 while leaving the feature checkout alone. Applying its original delta to that moving root gives 243 wrong, missing or extra paths. Advancing only to the merge happened to give zero errors. Pin the parent snapshot until a replacement view is verified.

## Is a persisted path overlay worth keeping?

Exploratory Python/SQLite read probe on the lagging case, same host as the syntax probe. Precompute the actual current map. Use the same two-revision pool in separate databases with a blob primary key and no rowid. Compare one read transaction per connection over 40 rounds, rotating the first arm. Charge open, fetch, reconstruction and close, excluding discovery and hashing. Check each resulting path and payload against the full answer. For the overlay, join base minus overridden paths with non-deleted overrides and verify the resulting keys against the current map.

| Operation | Median ms |
|---|---:|
| Individual object lookups in one transaction | 5.46 |
| Batch of required keys | 4.57 |
| Persisted base plus overlay join | 4.58 |
| Read every object in this small two-version pool | 1.75 |

The overlay added 36,864 database bytes in this run. Batch and overlay were too close to pick a winner. An earlier pilot used different transaction boundaries and was excluded. A full table read grows with unrelated history. None of these timings covers the cost of publishing views or concurrent writes.

## Can parent-derived lookup work be reused?

Model Scion's derived-data idea separately from its service topology. For the [five names](jcodemunch/frontend-lab.md) build sets of path and byte ranges whose occurrence spans equal a requested spelling. Remove prior contributions of changed or deleted paths and inspect syntax tuples from replacements only. Compare every resulting set to fresh reconstruction. This tests incremental maintenance, not binding proof. The 27 occurrences on the pinned main include non-call syntax.

| Transition | Replacement tuples inspected | Full rebuild tuples |
|---|---:|---:|
| Main to ten commits behind | 4,514 | 34,824 |
| One edited declaration there | 257 | 34,824 |
| Revert that edit | 257 | 34,824 |
| Divergent parents | 1,787 | 14,420 |
| Old feature to much later main | 30,479 | 35,928 |

Both histories matched full reconstruction through change, sibling read, revert and advance. Dropping the generator file made the prior result wrong in both cases. Applying the deletion recovered the full result. Counts exclude comparison of live maps, filtering old matches, copying sets, resolution and response work. Large changes can erase the benefit.

## Candidate local design and rejection criteria

- **One root per repository, immutable versions.** A main pointer names a completed snapshot. Each worktree pins a compatible snapshot ID and its own checkout generation, regardless of branch name. A detached checkout can use any compatible base or start empty. Compare main, an available nearer ancestor and the last verified worktree view by measured cost. Git history is optional.
- **Two distinct hashes.** Use a versioned syntax key over dialect, grammar, extraction rules and live bytes. Derive a separate snapshot digest from a canonical length-delimited ordered list of relative paths and object IDs, with explicit membership and coverage policy. Partition view lookup by repository, checkout identity and generation. Never key handles or proof by body hash. Missing, ignored and unreadable are distinct states.
- **Private differences, shared facts.** Represent add, replace and remove in the checkout view. Validate membership and content even when Git is clean. A rename can reuse syntax but must resolve imports from the new path. A manifest-only change invalidates dependent proofs even with zero new parses. Keep reverse lookup entries provisional until current binding, configuration and source checks pass.
- **Safe publication.** Publish an immutable parent and change set before conditionally switching the worktree pointer if its captured generation and prior view still match. Pin readers through the request. Retry or discard a losing writer. Bound retained history, flatten expensive chains, reclaim only unreferenced objects and fall back to live reconstruction on eviction. Test open readers during cleanup, process death and reset.
- **Separate scheduling from representation.** Compare an existing process doing bounded publication with an optional single per-user coordinator reading the same cache format. Require private local access, cancellation, recovery and an independent off switch. A daemon must beat the simpler option at equal current evidence including setup, idle cost, concurrent cold starts and failure recovery. A watcher can prioritize a file, never certify freshness.
- **Stop rule.** Reject any stale or cross-worktree result. After the [retrieval gates](../engineering/backlog/174.md#retrieval-roadmap), retain a persisted overlay only if it beats batched live reconstruction on held-out histories at the frozen resource limits, including maintenance. Keep the shared file store alone if only parse reuse helps. No production architecture is selected here.
