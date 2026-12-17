# What should a new worktree inherit?

**15 December 2026 · Architecture investigation for [stories 1 and 2](../openspec/changes/index-verified-relationships/tasks.md).** Three agents open related checkouts. Can they reuse syntax and find uses after a save, without one agent seeing another's files?

**Decision.** [Keep shared immutable facts and live membership](#what-should-ship-for-two-agents). A path overlay saved no additional parsing. Keep explicit preparation for JS/TS relationships.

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

## What should ship for two agents?

**Keep shared immutable facts and reconstruct membership from live files.** Use explicit preparation for JS/TS reference sharing. Keep generation and reader protection. The [release at 1d74644d](https://github.com/mortenbroesby/astrograph/tree/1d74644d8feb2437364eff2522463f57f35c2f8c) includes [current-input priority](https://github.com/mortenbroesby/astrograph/pull/881).

### Branch history replay

The four policies above reproduced both extraction counts, the one and ten deletions, and the 243-path moving-parent failure. All reconstructed maps matched live syntax digests when the base stayed pinned. After revert, repeat the same edit in the second child. Isolated and private policies each parse once more. Both shared policies reuse the edit.

For the divergent trace include the final jump to 1f7ac856. Charge every visit for walking the exported files, reading, hashing and retrieving or extracting syntax. Encode sorted compact JSON path-to-key maps, using null for deletions in overlays. Retain the original parent for overlays. Count all distinct syntax payloads per store and the latest encoded views. These are logical bytes excluding database overhead. Times include process communication and view reconstruction in one diagnostic run, so small differences cannot establish a speed advantage.

| Policy | Divergent bytes | Scan + view ms | Lagging bytes | Scan + view ms |
|---|---:|---:|---:|---:|
| Isolated | 809,619 | 737 + 3 | 1,163,557 | 1,176 + 4 |
| Shared objects | 519,567 | 557 + 3 | 509,395 | 754 + 4 |
| Main plus private overlays | 540,211 | 592 + 3 | 496,237 | 777 + 4 |
| Hybrid | 503,153 | 551 + 3 | 448,877 | 755 + 4 |

Separately exercise the release with caching disabled, isolated caches, per-child copies of the prepared declaration and reference stores, one pool, and one pool with a parent reader holding its snapshot. Prepare the parent and both children, query both children concurrently in fresh processes, repeat after the restored-time edit, each parent move and revert. Check both validateName sites against current bytes and zero validateTest uses after the rename. Include preparation, copies, requests and exits. Exclude fixture changes and grading. All 400 replies across four alternating rounds matched the corresponding live answers. The shared pool took median totals of 2.26 and 2.22 seconds versus 4.21 and 3.94 live. These release configurations do not implement persisted path overlays.

Keep the growth condition for expanding a pinned snapshot. On the lagging branch, relaxing it let 29 new facts fit alongside 327 existing facts in 92,766 bytes. The private change saved 24.24% across six pairs with five wins. But with both readers holding their snapshots, a reset deferred all 327 eligible facts until the resetting reader queried again. Preserve that counterexample for [2.6](../openspec/changes/index-verified-relationships/tasks.md).

### When to publish

Use the [two-checkout sequence](../benchmarks/local-index/compact-relationships.md#two-linked-checkouts-and-one-restart) with six orders rotating three arms. Compare the frozen synchronous post-flush control, a private variant with one outstanding batch and a 50 ms shutdown wait, and current explicit preparation. Both controls capture bounded exclusions during requests. The release also saves import offsets. This compares complete strategies, so the difference cannot be attributed solely to scheduling.

| Strategy | Median first pair including setup | Median total including exit |
|---|---:|---:|
| Synchronous after flush | 1,517 ms | 2,839 ms |
| Background after flush | 1,487 ms | 2,777 ms |
| Explicit preparation | 776 ms | 1,856 ms |

The worker saved 1.47% over synchronous publication, winning three pairs. Explicit preparation won all six against the worker. Even giving the worker zero preparation cost in a separate six-pair run, explicit preparation won all six by a paired median 17.26% and 383 ms. First delivery took 774 versus 954 ms. Median disk allocation was 584 versus 80 KiB including declaration preparation only on the explicit arm. All 900 replies matched across corresponding inputs and retained partial coverage.

A 30-second pause after syncing temporary data delayed the synchronous session's next answer and shutdown. A sibling still answered. The worker skipped busy publication and abandoned the stalled batch on exit. Both controls recovered after writer death, suppressed publication after broken output and kept pre-reset records out of the new generation. With the release writer stopped, a sibling answered live in 1.01 seconds. Competing preparation reported unavailable after 3.01 seconds. After killing the writer, retry published 327 facts and another checkout reused all 327. Keep speculative publication out of ordinary requests.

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
