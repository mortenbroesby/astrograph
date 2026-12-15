## Context

The [Frontend Lab probes](../../../comparisons/jcodemunch/frontend-lab.md) isolate four costs and gaps. Each needs its own test.

| Path today | Consequence | Change |
|---|---|---|
| [Preparation](../../../src/prepare_index.rs) writes declarations to the [local index](../../../src/index.rs). | A successful declaration hit says nothing about consumers. | Add a separately versioned relationship record and coverage receipt. |
| [Hierarchy](../../../src/call_hierarchy.rs) discovers, sorts and analyzes eligible files. References also check forwarding. [Impact](../../../src/call_impact/frontier.rs) builds a fresh frontier. | Repeated parsing and candidate construction. Unrelated directories can exhaust 16 configuration checks. | Reuse syntax facts and invert them into a request-local candidate map before validation. |
| Incoming hierarchy currently disables package traversal. The [workspace resolver](../../../src/local_import/workspace_package.rs) requires an installed package and excludes TS. | Real source-only consumers stay invisible. | Prove local workspace membership and explicit exports in all affected directions. |
| [Caller selection](../../../src/call_hierarchy/analysis.rs) can stop at an anonymous function without a name. | The call disappears even when the reference is known. | Preserve the verified site independently of a named caller or route. |

## Goals / Non-Goals

Pay for structural extraction once and reuse it across processes. Deliver current, inspectable evidence in a source-only checkout as well as an installed workspace. Keep live execution available for disabled or unavailable storage. Do not model runtime scheduling, infer dynamic dispatch, execute package code, index dependencies or replace the C# preparation contract.

## Decisions

### Store file facts, resolve against the current checkout

The [worktree investigation](worktree-reuse.md) tests what already survives a checkout change, the cost of reusing syntax spans and an omission that a content key alone cannot detect. Compare [shared objects, main inheritance and parent-derived lookups](../../../comparisons/worktree-indexing.md) against isolated caches. Treat the choice of a coordinator as a separate question. A watcher or daemon remains a separate benchmark decision.

Extend the existing SQLite store and generation mechanism. Use a typed, versioned record per dialect and content digest. Derive compact byte spans and kinds for declarations, reads, writes, call expressions, local aliases, scopes, import/export names and specifiers, forwarding, unsupported constructs and anonymous boundaries. Preserve uncertainty when extraction cannot prove absence. Store neither excerpts nor final edges, absolute dependency locations or process handles. Resolve relative paths and packages only after associating a record with its current file. Include grammar, extraction rules, format and checkout generation in compatibility checks. Keep policy-sensitive resolution out of the content key.

Start with in-memory reverse postings built from current records. Measure decode and assembly separately. A persisted reverse graph adds deletion and relocation hazards and is justified only if the measured assembly cost blocks the gate. A long-running watcher misses edits across restarts. A higher global budget still repeats the same work. Reuse rusqlite and Tree-sitter before considering another dependency.

### One planner for indexed and live work

1. Capture the selected root, generation, current eligible paths and exact bytes with existing discovery, ignore, file and byte limits. Verify content even after same-size changes with restored timestamps. A fresh request must see added and removed consumers, including a previously empty result.
2. Load checked records or compute missing facts from those bytes. Reject wrong keys, invalid spans, unsupported versions, malformed or oversized payloads. Treat the store as disposable. Never infer absence from a missing, untrusted or incomplete record. Recompute or explicitly qualify the gap. Test a valid-looking deleted posting, including a recomputed checksum. If integrity cannot be established, require live negative verification before claiming absence.
3. Build reverse candidates by possible destination and exported name, following supported renames, aliases and forwarding with cycle guards. Always include the selected module. Include value-only reads for references. Keep unknown dependencies conservative. Validate relevant importers before unrelated work. Bound record decoding, fan-out and proof work independently. Collect deterministic counters for bytes read, hits, misses, parses, AST visits, binding passes, validations, candidate and verified sites.
4. Prove candidates with existing lexical checks, writes, shadowing, configuration, package and uniqueness rules. Reopen exact source spans for all evidence. Revalidate membership, relevant manifests, configuration, links, sources and generation before delivery, including negative results. On concurrent changes retry within bounds or return an explicit retry. A cached candidate cannot establish a relationship by itself.
5. Keep depth, response bytes, source, memory, edge and configuration bounds. Charge actual work and distinguish skipped work from unresolved evidence. A cache hit must not reset a budget. Keep uncapped AST traversal specific to impact. Do not count unvisited files as resolved. Keep complete routes intact under truncation.

### Prepare and refresh

Extend the existing CLI preparation and inventory lifecycle with a separate relationship summary. Reuse current root isolation, permissions, private external directory and disabled-cache semantics. Report eligible, reused, written and unprepared counts with reasons. Count only committed writes. Separate declaration and relationship limits. Bound transactions and reject obsolete generation publication after reset. A cancelled run may retain individually verified records but cannot publish a complete snapshot. Automatic filling follows the existing after-delivery rule. Explicit preparation is an opportunity to front-load work. No new required query parameter or second public query implementation.

### Retention across sessions

Use the [automatic cleanup policy and pressure controls](retention.md) for all disposable record families. Protect active dependencies across clients, rank inactive data by demand and age, and reclaim space in bounded batches. Preserve checkout identity and reset barriers independently of residency.

### Workspace and callback semantics

For a declared dependency and a unique local workspace member, prove the exact literal export, package identity and target under the active root. Distinguish source workspace evidence from installed resolution. Reject an incompatible or competing package, ambiguous membership, unsupported configuration, a nearer conflicting installation, escape or stale link. Preserve unresolved evidence for conditions, patterns and external packages outside the supported subset. Do not assume a runtime loader accepts TypeScript. Qualify .ts and .tsx independently.

Separate a verified invocation from the enclosing named declaration. For anonymous callbacks expose the call span, anonymous boundary and optional lexical owner as context. Never construct an owner-to-target direct edge or additional impact hop through lexical containment. Keep a direct site and a nested site in the same function distinct. Return a bounded, typed site collection in hierarchy and impact, with omissions explicit. Preserve exact identifier references independently. Share typed results across supported adapters. Incoming hierarchy remains MCP-only unless separately scoped.

## Risks / Trade-offs

- Full content checks may dominate. Measure discovery, digest, decoding, proof and serialization before changing freshness policy. A missed performance gate requires a revise decision.
- Missing syntax facts can silently drop consumers. Compare against independently labeled actual source and a forced live path. Inject damaged records and edits. Keep uncertain files eligible.
- Extra site evidence costs response bytes. Test tiny budgets and absent names. Never promote a partial empty result to proof of absence.
- The eight production sites include named and nested contexts. Report direct named callers, callback sites and value references separately even when another tool combines them.

## Rollout and decision

Deliver in [story order](tasks.md). Establish the live semantic baseline first. Qualify cached planning against that baseline before extending workspace and callback semantics on both paths. Preserve the existing release and the old measured head as external controls. On failure disable reuse for affected facts, invalidate their namespace and replay live. Make no migration of derived data. Require an independent retain or revise decision before declaring parity.
