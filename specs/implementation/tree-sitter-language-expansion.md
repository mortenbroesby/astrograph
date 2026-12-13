# Rebuild the Tree-sitter engine for language expansion

**Proposed epic · [Roadmap](../roadmap.md) · [#458](../../engineering/backlog/458.md) · [Design](../../openspec/changes/expand-tree-sitter-languages/design.md) · [Acceptance scenarios](../../openspec/changes/expand-tree-sitter-languages/specs/declaration-language-support/spec.md) · [Delivery checklist](../../openspec/changes/expand-tree-sitter-languages/tasks.md)**

## Architectural decision requested

Make grammar loading, tree traversal and symbol extraction a shared runtime used by all declaration tools. Replace the current collection of dialect checks, direct parser construction and operation-specific extraction callbacks in stages. Make a reviewed offline grammar bundle and a generic tree walker the default route for onboarding. Keep specialised extraction where independent fixtures show it is needed.

This is a substantial internal migration. Deliver Go and Rust through the new engine to prove it can grow. Adding two more branches to the existing dispatcher would leave the epic unfinished.

## The developer journey

“Which implementation of Calculate rounds the fee, and does it still round after my edit?”

A checkout contains a TypeScript client, two Go receivers called Preview and Invoice with a Calculate method each, and a Rust reconciliation tool with an Invoice implementation. The agent should be able to do the following.

1. Search for Calculate. Distinguish the Go candidates by file, owner and span even when they share a file. Explain a truncated result before claiming uniqueness.
2. Open Invoice.Calculate. Cite the exact rounding expression. Outline the Rust file and open its corresponding method by name without assuming a cross-language call edge.
3. Edit only one worktree. Reject the old selection, reopen current source and explain what changed. The other worktree still shows the original expression.

The acceptance unit is a discoverable declaration that opens at the correct bytes, survives the edit workflow and stays within the caller's budget. A grammar count cannot tell us whether any of these steps works.

## What we have to change

The [migration](../../openspec/specs/declaration-language-support/spec.md) established reusable grammar and query pairs. The [Go test](../../src/declarations/registered/tests.rs) already proves simple receiver captures with UTF-8 and CRLF. It bypasses production discovery, preparation, cached search, adapter projection and installed packaging. Those are the gaps this epic closes.

| Layer | Today | Intended outcome |
| --- | --- | --- |
| Grammar supply | Individually pinned crates and local JS/TS grammars | One reviewed set available offline on each supported target, with an explicit identity per grammar |
| Routing | Python checks at several call sites, C# declaration routing and JS-family mode checks | One declaration lookup for a path and operation, retaining dialect-specific semantics |
| Extraction | Shared captures plus branches for existing languages | Common coordinate and evidence rules with small language-owned decisions |
| Retrieval | Tool-specific projections and content-keyed caches | New languages flow through existing tools, with documented differences between supported operations |
| Promotion | A grammar can pass an engine test alone | Require installed discovery, exact reading, edit and failure evidence for every advertised operation |

## Delivery order

Each row is a milestone. Split it into independently verifiable contracts using the [checklist](../../openspec/changes/expand-tree-sitter-languages/tasks.md). Agree the scope and evidence on reviewed main before claiming work. No implementation is authorised by this plan.

| Milestone | Depends on | What ships or is decided | Evidence to advance |
| --- | --- | --- | --- |
| A. Freeze the baseline | Existing migration | Original mixed fixture, independent expected results, installed cost baseline and agreed regression limits | Current four language families replay correctly. Go and Rust reproduce the discovery gap. A wrong owner and shifted byte fail the checker. |
| B. Establish the language catalogue | A | Separate file classification, capability selection and lazy grammar acquisition behind one boundary. Use current dependencies first. | Route every existing dialect and operation against frozen expectations. Prove an unavailable grammar cannot poison another language. |
| C. Qualify grammar supply | A, B for integration | Compare pinned individual grammars with a curated bundled provider. Select a delivery mechanism or keep the current one. | Installed offline first use, dependency review, native builds and resource comparisons support the choice. A failed pack experiment can close with a decision to retain pinned crates. |
| D. Build the extraction engine | B | Add a shared cursor walk, per-language rules, optional specialised extraction and one checked symbol representation. | Shadow Python and C# against labels and predecessor. Reject duplicate or invalid spans and remove the shadow path after cutover. |
| E. Migrate consumers | C decision and D | Move JS/TS and all existing declaration consumers, cache writers and Python parser acquisition. Remove superseded routing. | Split by consumer into reversible PRs. Verify legacy results, budgets, failure states, cache upgrades and unchanged relationship evidence. |
| F. Deliver Go | E | Promote the existing test grammar through the complete declaration journey. | Real Go checkout and original collision fixtures pass, including grouped declarations, generic receivers and an edit. |
| G. Deliver Rust | F reviewed | Reuse the same path for a different ownership model. Exercise it on Astrograph itself. | An inherent method is distinguishable from same-named unrelated methods. Macro and trait boundaries are honest. Existing scopes still pass. |
| H. Qualify expansion | F and G | Publish the verified matrix and a repeatable language contribution procedure. | A fresh contributor can register a test language without changing search, storage or protocol code. A mixed-language agent trial records delivered evidence and citations independently. |

The provider boundary and a reproducible offline grammar set are required. Replacing the underlying crate supplier is optional. Go and Rust follow the pinned route if it meets the agreed gates and a pack adds cost or risk. If both routes miss a required gate, keep the registrations test-only and report the failing target or budget.

## Scope of the first releases

| Operation | Go and Rust target | Evidence outside that target |
| --- | --- | --- |
| Lexical search and range reads | Preserve current behaviour | Text matches alone cannot establish a declaration |
| File and directory outline | Source-ordered supported declarations, with owners when applicable | Layout view retains existing file visibility |
| Exact search and named-file lookup | All in-scope matches with current source and deterministic ties | No inferred overload resolution |
| Ranked symbols and prepared index | Same supported scope under cold, warm and edited reads | No new ranking model |
| MCP selections | Current byte-exact source or stale without an excerpt | No persistent handle across sessions |
| References, callers, change impact, compiler data | Existing supported routes unchanged | Separate proposal and independent ground truth per language |

Keep JS/TS, Python and C# expansion separate. For example, TypeScript type aliases can be searchable while absent from an outline. Unifying routing must preserve that distinction. Future changes can deliberately extend individual projections.

## How to choose the next language

After Rust, rank actual blocked developer journeys by frequency, evidence lost and cost to close. Compare a conventional grammar such as Java with an embedded-language case such as Vue. Java tests whether a new language needs only registration, query rules and tests. Vue tests whether a declaration inside a script can be mapped to the original document after multibyte text, multiple blocks and edits. Require original-file source round trips before advertising embedded support.

Consider richer fields, constants or type projections in existing languages if they resolve more observed failures. Add a shared abstraction only after two concrete cases expose the same missing behaviour. Stop expansion if newly supported files crowd relevant existing results out of the default budget and scoped retrieval cannot recover them.

## Evidence and ownership

The planning owner maintains [#458](../../engineering/backlog/458.md). The implementation owner for each approved contract records its pinned inputs, measurements, limitations and reversal decision on the PR. An independent verifier replays the public operations against separately labelled source. Update the checklist with merged evidence and name the next unresolved gate. The release owner separately decides dependency, packaging and publication changes.

Record three outcomes separately. A merged extractor establishes source behaviour. An installed replay establishes distribution behaviour. An ordinary agent session establishes whether an agent discovered and used that evidence. Report unsupported and failed cases in each outcome.
