# Rebuild the Tree-sitter engine for language expansion

**Implementation and installed qualification complete · [Roadmap](../roadmap.md) · [#458](../../engineering/backlog/458.md) · [Design](../../openspec/changes/archive/2026-12-15-expand-tree-sitter-languages/design.md) · [Acceptance scenarios](../../openspec/changes/archive/2026-12-15-expand-tree-sitter-languages/specs/declaration-language-support/spec.md) · [Delivery checklist](../../openspec/changes/archive/2026-12-15-expand-tree-sitter-languages/tasks.md)**

## Architecture

The production engine selects a typed registration by path and operation, loads linked grammars lazily and checks declarations against original bytes. Zig and Rust share a bounded walker. JavaScript and TypeScript retain specialised extraction and validation. Python and C# retain language-specific queries. All producers use the same checked projection boundary.

See [supported operations and contributor steps](../../docs/declaration-support.md) and [merged evidence and remaining qualification](../../engineering/backlog/458.md#production-language-expansion).

## The developer journey

“Which implementation of Calculate rounds the fee, and does it still round after my edit?”

A checkout contains a TypeScript client, two Zig containers called Preview and Invoice with a Calculate method each, and a Rust reconciliation tool with an Invoice implementation. The agent should be able to do the following.

1. Search for Calculate. Distinguish the Zig candidates by file, owner and span even when they share a file. Explain a truncated result before claiming uniqueness.
2. Open Invoice.Calculate. Cite the exact rounding expression. Outline the Rust file and open its corresponding method by name without assuming a cross-language call edge.
3. Edit only one worktree. Reject the old selection, reopen current source and explain what changed. The other worktree still shows the original expression.

The acceptance unit is a discoverable declaration that opens at the correct bytes, survives the edit workflow and stays within the caller's budget. A grammar count cannot tell us whether any of these steps works.

## Migration baseline

The [migration](../../openspec/specs/declaration-language-support/spec.md) established reusable grammar and query pairs. The first Zig slice exercises production discovery, preparation, cached search and adapter projection in the existing engine. Later qualification verifies the same path in an installed build.

| Layer | Before expansion | Intended outcome |
| --- | --- | --- |
| Grammar supply | Individually pinned crates and local JS/TS grammars | One reviewed set available offline on each supported target, with an explicit identity per grammar |
| Routing | Python checks at several call sites, C# declaration routing and JS-family mode checks | One declaration lookup for a path and operation, retaining dialect-specific semantics |
| Extraction | Shared captures plus branches for existing languages | Common coordinate and evidence rules with small language-owned decisions |
| Retrieval | Tool-specific projections and content-keyed caches | New languages flow through existing tools, with documented differences between supported operations |
| Promotion | A grammar can pass an engine test alone | Require installed discovery, exact reading, edit and failure evidence for every advertised operation |

## Delivery order

Split these milestones into independently verifiable contracts using the [checklist](../../openspec/changes/archive/2026-12-15-expand-tree-sitter-languages/tasks.md). The engineering queue records approved scope and evidence on reviewed main.

| Milestone | Depends on | What ships or is decided | Evidence to advance |
| --- | --- | --- | --- |
| A. Implement Zig in the engine | Existing migration | Register the pinned Zig grammar behind the lazy provider, select an explicit Zig dialect, and use the shared walker and checked symbols through existing declaration operations. | A compact fixture exercises file and directory outline, exact lookup and search, ranked search, index preparation and MCP selection. Positive, malformed and excluded cases verify source, ownership and coverage. |
| B. Implement Rust through the same engine | A | Register Rust and add language-owned rules for file items and inherent methods. Resolve any shared boundary Zig and Rust expose together. | A named inherent method is distinguishable from same-named unrelated methods, and trait and macro boundaries are honest. |
| C. Complete existing-consumer migration | B | Move remaining declaration consumers and parser acquisition to the shared runtime. Remove superseded routing and preserve existing dialect and operation differences. | Independently labelled legacy evidence, cache upgrade and rollback, failure states and relationship controls pass. |
| D. Qualify the settled architecture | A–C | Verify installed builds offline, review grammar provenance and resource costs, and publish the supported operation matrix and contribution procedure. | A contributor registers a test language without changing search, storage or protocol code. Full installed, regression and cost checks pass. A mixed-language agent trial records delivered evidence and citations independently. |

Use the pinned linked grammar route for implementation. Compare a curated supplier during qualification if it could reduce maintenance within the same offline and distribution constraints.

Go remains parked until explicitly resumed. The [existing test registration](../../src/declarations/registered/tests.rs) is available if that work restarts.

## Scope of the source implementation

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

## Installed grammar qualification

Keep the linked bundle. [Cargo.lock](../../Cargo.lock) pins one runtime (0.27.2) with tree-sitter-language 0.1.9. Registry archives are checksum-locked. Build with Rust 1.90.0, a C11 compiler and archiver. Each production parser ships generated C. The [pinned generator and inputs](../../src/declarations/registered/grammars/README.md) cover the patched flattened JS and TS grammars, their scanners, headers, generated sources and upstream notices. From that directory, `shasum -a 256 -c SHA256SUMS` verified 25 entries. Regeneration uses CLI 0.25.10 and stays outside installation.

| Parser | Version | ABI | External scanner | Source |
| --- | --- | ---: | --- | --- |
| JavaScript and JSX | 0.25.0 | 15 | yes | patched local package |
| TypeScript and TSX | 0.23.2 | 14 | yes | two local parser variants |
| Rust | 0.24.2 | 15 | yes | registry |
| Zig | 1.1.2 | 14 | no | registry |
| Python | 0.25.0 | 15 | yes | registry |
| C# | 0.23.5 | 15 | yes | registry |

The [distribution notices](../../LICENSE) include the MIT texts for the runtime, language bridge and each parser. Zig declares MIT but its crate omitted the notice. [#745](https://github.com/mortenbroesby/astrograph/pull/745) supplied the missing notices. Go remains test-only. No alternative supplier demonstrated preservation of the patched dialects or lower maintenance here. Reopen only with a pinned subset, dependency and duplicate runtime inventory, first incompatible case and offline results on both targets.

The [registration tests](../../src/declarations/registered/tests.rs) eagerly validate the full set and reject an absent field and invalid query. For an independent runtime failure, export af383427 to a fresh target and change only LANGUAGE_VERSION in the generated JavaScript parser from 15 to 16. Verify the rebuilt object path before running prepare-index on one JS, one TS and one Markdown file. The incompatible registration was unavailable, preparation wrote only TS and reported one unprepared file. TS outline and the scoped text read stayed current. Restoring the original executable reused TS and wrote one JS record. No failure row survived.

The [operation matrix and contributor exercise](../../docs/declaration-support.md) apply unchanged to the language boundaries. The test-only Java 0.23.5 counterexample reproduced with an unmodified engine.rs (SHA-256 1e116199947e6572bb3a4a3b01ded9c6498e613d4dde55cf3dce4e5c868b4b5e). In a mixed source, retain the method owned by Cabin and reject the ownerless method at the language's member-only rule. No shared traversal change or Java dependency is warranted.
