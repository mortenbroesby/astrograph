# Rebuild the Tree-sitter engine for language expansion

**Proposed epic · [Roadmap](../roadmap.md) · [#458](../../engineering/backlog/458.md) · [Design](../../openspec/changes/expand-tree-sitter-languages/design.md) · [Acceptance scenarios](../../openspec/changes/expand-tree-sitter-languages/specs/declaration-language-support/spec.md) · [Delivery checklist](../../openspec/changes/expand-tree-sitter-languages/tasks.md)**

## Architecture

Make grammar loading, tree traversal and symbol extraction a shared runtime used by all declaration tools. Replace the current collection of dialect checks, direct parser construction and operation-specific extraction callbacks in stages. Make a reviewed offline grammar bundle and a generic tree walker the default route for onboarding. Keep specialised extraction where independent fixtures show it is needed.

Start the migration with Zig in the production declaration engine. Route Zig through explicit dialect selection, the shared lazy grammar provider and walker, checked symbols and existing operations. Rust follows through the same boundaries and tests whether they are reusable.

## The developer journey

“Which implementation of Calculate rounds the fee, and does it still round after my edit?”

A checkout contains a TypeScript client, two Zig containers called Preview and Invoice with a Calculate method each, and a Rust reconciliation tool with an Invoice implementation. The agent should be able to do the following.

1. Search for Calculate. Distinguish the Zig candidates by file, owner and span even when they share a file. Explain a truncated result before claiming uniqueness.
2. Open Invoice.Calculate. Cite the exact rounding expression. Outline the Rust file and open its corresponding method by name without assuming a cross-language call edge.
3. Edit only one worktree. Reject the old selection, reopen current source and explain what changed. The other worktree still shows the original expression.

The acceptance unit is a discoverable declaration that opens at the correct bytes, survives the edit workflow and stays within the caller's budget. A grammar count cannot tell us whether any of these steps works.

## What we have to change

The [migration](../../openspec/specs/declaration-language-support/spec.md) established reusable grammar and query pairs. The first Zig slice exercises production discovery, preparation, cached search and adapter projection in the existing engine. Later qualification verifies the same path in an installed build.

| Layer | Today | Intended outcome |
| --- | --- | --- |
| Grammar supply | Individually pinned crates and local JS/TS grammars | One reviewed set available offline on each supported target, with an explicit identity per grammar |
| Routing | Python checks at several call sites, C# declaration routing and JS-family mode checks | One declaration lookup for a path and operation, retaining dialect-specific semantics |
| Extraction | Shared captures plus branches for existing languages | Common coordinate and evidence rules with small language-owned decisions |
| Retrieval | Tool-specific projections and content-keyed caches | New languages flow through existing tools, with documented differences between supported operations |
| Promotion | A grammar can pass an engine test alone | Require installed discovery, exact reading, edit and failure evidence for every advertised operation |

## Delivery order

Split these milestones into independently verifiable contracts using the [checklist](../../openspec/changes/expand-tree-sitter-languages/tasks.md). The engineering queue records approved scope and evidence on reviewed main.

| Milestone | Depends on | What ships or is decided | Evidence to advance |
| --- | --- | --- | --- |
| A. Implement Zig in the engine | Existing migration | Register the pinned Zig grammar behind the lazy provider, select an explicit Zig dialect, and use the shared walker and checked symbols through existing declaration operations. | A compact fixture exercises file and directory outline, exact lookup and search, ranked search, index preparation and MCP selection. Positive, malformed and excluded cases verify source, ownership and coverage. |
| B. Implement Rust through the same engine | A | Register Rust and add language-owned rules for file items and inherent methods. Resolve any shared boundary Zig and Rust expose together. | A named inherent method is distinguishable from same-named unrelated methods, and trait and macro boundaries are honest. |
| C. Complete existing-consumer migration | B | Move remaining declaration consumers and parser acquisition to the shared runtime. Remove superseded routing and preserve existing dialect and operation differences. | Independently labelled legacy evidence, cache upgrade and rollback, failure states and relationship controls pass. |
| D. Qualify the settled architecture | A–C | Verify installed builds offline, review grammar provenance and resource costs, and publish the supported operation matrix and contribution procedure. | A contributor registers a test language without changing search, storage or protocol code. Full installed, regression and cost checks pass. A mixed-language agent trial records delivered evidence and citations independently. |

Use the pinned linked grammar route for implementation. Compare a curated supplier during qualification if it could reduce maintenance within the same offline and distribution constraints.

Go remains parked until explicitly resumed. The [existing test registration](../../src/declarations/registered/tests.rs) is available if that work restarts.

## Scope of the first releases

| Operation | Zig and Rust target | Scope boundary |
| --- | --- | --- |
| Lexical search and range reads | Preserve current behaviour | Text matches alone cannot establish a declaration |
| File and directory outline | Source-ordered supported declarations, with owners when applicable | Layout view retains existing file visibility |
| Exact search and named-file lookup | All in-scope matches with current source and deterministic ties | No inferred overload resolution |
| Ranked symbols and prepared index | Same supported scope under cold, warm and edited reads | No new ranking model |
| MCP selections | Current byte-exact source or stale without an excerpt | No persistent handle across sessions |
| References, callers, change impact, compiler data | Existing supported routes unchanged | Separate proposal and independent ground truth per language |

Zig starts with file-level named functions, direct file-level `const` bindings to `struct`, `union` and `enum` declarations, and named functions directly inside those containers as methods. Use the binding name as the syntactic owner. Exclude local declarations and test blocks.

Keep JS/TS, Python and C# expansion separate. For example, TypeScript type aliases can be searchable while absent from an outline. Unifying routing must preserve that distinction. Future changes can deliberately extend individual projections.

## How to choose the next language

After Rust, rank actual blocked developer journeys by frequency, evidence lost and cost to close. Compare a conventional grammar such as Java with an embedded-language case such as Vue. Java tests whether a new language needs only registration, query rules and tests. Vue tests whether a declaration inside a script can be mapped to the original document after multibyte text, multiple blocks and edits. Require original-file source round trips before advertising embedded support.

Consider richer fields, constants or type projections in existing languages if they resolve more observed failures. Add a shared abstraction only after two concrete cases expose the same missing behaviour. Stop expansion if newly supported files crowd relevant existing results out of the default budget and scoped retrieval cannot recover them.

## Evidence and ownership

The planning owner maintains [#458](../../engineering/backlog/458.md). The implementation owner for each approved contract records its pinned inputs, measurements, limitations and reversal decision on the PR. An independent verifier replays the public operations against separately labelled source. Update the checklist with merged evidence and name the next unresolved gate. The release owner separately decides dependency, packaging and publication changes.

Record three outcomes separately. A merged extractor establishes source behaviour. An installed replay establishes distribution behaviour. An ordinary agent session establishes whether an agent discovered and used that evidence. Report unsupported and failed cases in each outcome.
