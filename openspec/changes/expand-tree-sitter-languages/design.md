# Design

## Context

The [epic](../../../specs/implementation/tree-sitter-language-expansion.md) targets a local engine that can grow beyond its original languages. The first increment delivers one complete Zig declaration journey through the production engine. Rust is the second increment and the first reuse of that architecture. Derive implementation details from the [Tree-sitter traversal API](https://tree-sitter.github.io/tree-sitter/using-parsers/4-walking-trees.html), [query syntax](https://tree-sitter.github.io/tree-sitter/using-parsers/queries/1-syntax.html), pinned grammar node schemas and independent fixtures. Follow [clean-room guidance](../../../.agents/instructions/clean-room.md) in fresh implementation sessions. Do not import another product's source, rule tables, captures or expected output.

## Goals / Non-Goals

**Goals.** One local provider supplies a reviewed set of grammars. A reusable traversal produces checked symbols. Each language owns its rules and exceptional cases. All declaration tools consume that evidence. A routine language addition should change only dependency and catalogue entries, language rules, tests and scope documentation.

**Non-goals.** Runtime plugin installation, executing repository code, network grammar fetches at query time, a persistent syntax-tree service, universal name resolution, new MCP tools and changes to existing semantic claims. A grammar is sufficient to parse syntax. Every advertised operation still requires its own evidence.

## Decisions

### 1. Separate selection from loading

```text
eligible path + requested operation
    -> catalogue -> language, dialect, mode and support
    -> provider  -> compatible grammar + compiled rules
current bytes    -> parse -> validate -> walk or specialised extraction
    -> checked symbols + coverage -> operation projection -> CLI / MCP
                                -> versioned declaration cache
selection + current checkout    -> verify snapshot -> exact bytes or stale
```

[Dialect](../../../src/declarations/dialect.rs) currently combines JS-family grammar, module mode and declaration-file flags. Python appears as an absent dialect in [declarations](../../../src/declarations.rs), [preparation](../../../src/prepare_index.rs) and [file outlines](../../../src/file_outline.rs). [Search](../../../src/search.rs) constructs a separate Python parser. The [registered engine](../../../src/declarations/registered.rs) selects and initialises each grammar explicitly.

Introduce a finite, typed catalogue compiled with the binary. Separate the identity of a language from its parser variant and the requested operation. A registration owns path rules, supported operations, grammar key, extraction strategy, validation, projection policy and cache inputs. Keep the existing JS dialect data as payload. An unsupported path has no registration. Python has an explicit registration. Retain the distinct lexical and declaration casing rules.

Resolve special basenames and compound suffixes before ordinary extensions. Freeze .d.ts, .d.mts, .d.cts, .d.css.ts, JSX, TSX, module modes and upper-case cases. Detect ambiguous rules in verification. No trial parsing unrelated languages until one happens to return a match. Eligibility, ignore rules and path containment stay in the existing checkout walker.

### 2. Supply an offline grammar bundle

Define a bundle as the exact set linked or packaged for an Astrograph release. Start with a static table of approved grammar constructors. A provider resolves only known keys. On first use, acquire the language, check runtime compatibility, compile applicable queries and validate required node kinds, fields and capture names. Reuse immutable registrations. Keep mutable parser and cursor state request-local. Lazy initialisation saves setup work but does not reduce bytes of linked grammars.

Implement with the pinned linked bundle. Evaluate other suppliers during qualification on identical grammars and extraction rules where possible.

| Option | Test | Decision |
| --- | --- | --- |
| Curated bundle from pinned crates and existing vendored JS/TS | Pin upstream versions and local grammar digests. Build every supported target from the lockfile. | Initial implementation and control. Keep if the broader supplier adds no measurable onboarding benefit. |
| [Rust tree-sitter-language-pack](https://docs.rs/crate/tree-sitter-language-pack/latest) or equivalent curated provider | Pin a candidate, inspect features and transitive runtimes, try selecting only required grammars, verify actual offline behaviour and compatibility with our JS/TS variants. | Adopt only if it reduces per-language packaging work and passes every release gate. Record a reproducible rejection if a subset, compatible runtime or trusted offline build is unavailable. |
| External native or Wasm packs | Document distribution, ABI, lifetime, integrity and sandbox costs if static size becomes the blocker. | Deferred. Requires a separate owner decision and threat model. Never load a library named by a checkout. |

Track grammar source, revision, licence and notices, upstream patches, scanner, generator where applicable, Tree-sitter ABI, minimum Rust version, supported targets and digest. Check duplicate runtimes in the locked dependency graph. Compare the pinned Rust toolchain and native build matrix. Preserve vendored grammar behaviour until a replacement passes the entire migration corpus. Keep distribution and grammar choice independent of the extraction API.

At release verification eagerly exercise **all** advertised registrations, including rarely used ones. At runtime a failure affects only the requested language. Distinguish an unavailable grammar from malformed source and a valid empty result. Map to the existing unavailable or partial response appropriate to the operation. Record actionable language and cause in diagnostics without source text. Avoid caching a failed load as a successful empty parse. A clean process after a corrected installation must recover.

### 3. Replace extraction callbacks with a shared traversal and symbol model

Use the smallest useful input, a borrowed UTF-8 snapshot, dialect and requested operation set. Parse once per distinct snapshot, grammar and validation policy within the operation where possible. Repairs, bounded slice validation and embedded grammars are separate parses. Measure them explicitly. Keep trees, nodes and borrowed strings inside that lifetime. Do not retain trees in SQLite or across edits.

| Stage | Shared engine responsibility | Language responsibility |
| --- | --- | --- |
| Recognise | Resolve node and field names against the selected grammar once | Declare which nodes bind a name, where it is and which containers own children |
| Walk | Iterative TreeCursor enter and leave events, bounded scope stack, progress checks and deterministic source order | Declare descent boundaries and scope transitions, including excluded local bindings |
| Extract | Construct candidates from named fields or captures, retaining original ranges | Handle unusual names, grouped declarations, decorated definitions and receiver syntax |
| Resolve | Apply optional file-local reconciliation to collected candidates, validate owner references and deduplicate | Distinguish syntactic owners from ambiguous relationships, handle forward declarations where needed |
| Project | Filter visibility, order and limit whole results, preserve partial coverage | Declare tool-specific visibility and span policy with examples |

Use a table indexed by resolved node kind for ordinary rules. Node IDs are grammar-version-specific and must never be persisted. At each entry inspect only relevant fields. On exit restore the enclosing scope even for excluded subtrees. A matching declaration does not automatically make all its descendants public. Bound work on deep nesting, very many siblings, error recovery and cancellation. If a budget interrupts inspection, propagate partial coverage and discard incomplete cache writes.

Retain a query-backed strategy for structural patterns expressible more clearly in .scm, especially established JS/TS rules. Allow a specialised extractor to consume the same tree and return the same checked candidates for exceptional constructs. Select one primary producer per construct. Do not run two full extractors permanently or add a language switch to the generic walker. Compare the walker against existing query execution on identical inputs. If a simpler query strategy wins for a language, retain it and record why. If the shared walker cannot serve two languages without bespoke branches, revisit the abstraction before expanding.

### 4. Make a symbol safe to reopen

Replace the split between cached Declaration and the outline callback with one internal checked representation. Keep wire formats stable. A file result owns its source identity, parse outcome and ordered records. Each record carries the following information.

| Field | Invariant |
| --- | --- |
| Name and definition ranges | Half-open, nonempty UTF-8 boundaries into the original snapshot. The definition contains its name. |
| Kind and optional owner | Language-independent kind with explicit syntactic ownership. An owner name may lie outside the method span. Preserve duplicate names at distinct locations. |
| Visible operations | Outline, exact lookup and ranked search can differ. Keep separate spans only where existing behaviour requires them. |
| Presentation | Derive one-based inclusive lines from original bytes. Defer signature, documentation and decorator metadata until a caller needs them. |

Reject out-of-bounds or contradictory records before publication. A normalised parse buffer must preserve byte positions or provide a checked mapping back to original bytes. Never slice transformed text for evidence. Retain full-file selection identity so an edit outside the selected declaration also makes the handle stale. An internal record ID cannot establish identity across snapshots.

### 5. Migrate the readers and writers

| Existing boundary | Migration and deletion criterion |
| --- | --- |
| [Registration](../../../src/declarations/registered.rs) and [JS validation](../../../src/declarations/registered/validity.rs) | Wrap legacy captures behind the new contract, then migrate Python and C# separately. Retain JS/TS repairs and validity tests. Remove legacy branches when each projection agrees. |
| [Declaration search](../../../src/declarations.rs) and [outline](../../../src/file_outline.rs) | Read the same checked records for named lookup, exact, ranked, selections and outlines. Remove Python sentinels, duplicate extension lists and the old callback after both paths migrate. |
| [Index](../../../src/index.rs) and [prepare](../../../src/prepare_index.rs) | Move reader and writer together. Exercise predecessor caches before retiring the old payload. Preserve source, dialect and checkout controls. |
| [Search](../../../src/search.rs) and [caller analysis](../../../src/call_hierarchy/analysis.rs) | Use the provider for Python excerpt parsing and existing JS/TS parser entry points. Preserve distinct validation paths, import and caller semantics. Keep compiler-backed C# separate. |
| [Selection](../../../src/selection.rs), [CLI](../../../src/direct_cli.rs) and [MCP](../../../src/mcp.rs) | Preserve current-source checks, response envelopes, ordering, counts and truncation. Remove no guard on the assumption that a cached symbol remains fresh. |

Version the declaration payload and namespace. Hash the grammar and scanner inputs, dialect and mode, rules, projection and validation logic, format version and original source. Retain existing conservative invalidation until a narrower key is proven. Distinguish cached invalid syntax from a miss. Treat corrupt, incompatible or unavailable cache entries as misses. Bound decode and reuse existing safe storage. Confirm lexical caches remain correct when parser acquisition moves.

### 6. Implement Zig, then Rust

**Zig.** Recognise top-level named functions and top-level `const` declarations whose initializer is directly a `struct`, `union` or `enum` expression. The type record spans the binding. Recognise named functions directly inside those containers as methods, with the binding name and position identifying the owner. Stop descent into functions, test blocks and excluded nested declarations. Parse the original source bytes. Report malformed files with the existing explicit invalid or incomplete result as appropriate to the operation, and keep an unavailable grammar distinct from a valid empty file. Eligible `.zig` paths must reach file and directory outline, named lookup, exact and ranked search, index preparation and MCP selection via existing entry points.

**Rust.** Reuse the production provider, walker and checked records exercised by Zig. Cover file-level named functions, structs, enums and methods directly inside inherent impl blocks for simple local type names with optional generic arguments. Retain visibility and modifiers belonging to the item. Exclude leading attributes and docs from the span. Keep two impl blocks distinct by source position. Exclude trait implementations, trait declarations, nested functions, inline module contents, complex self types and macro-generated items from this first slice. Describe syntactic coverage without claiming cfg evaluation. Replace the [unsupported Rust control](../../../tests/test_file_outline.py) with a still-unsupported extension and add a positive Rust test in the same promotion.

**Later embedded languages.** Require a host-to-child byte mapping, explicit script grammar and independent host-range checks for every returned symbol. Reject unmappable ranges. Test multiple scripts, non-ASCII prefixes and line-ending changes. This is a future decision, outside Zig and Rust acceptance.

## Risks / Trade-offs

- **Regressions hidden by wider discovery.** Freeze old-language-only results and separately label mixed-checkout additions. Compare search order before limiting. Probe tight budgets, omitted matches and duplicate names. A legitimate new match can displace an old one.
- **New runtime cost.** Before broad qualification, record the comparison conditions and agree numeric limits with the owner for installed bytes, build time, cold start, peak memory and lookup latency. Pin checkout, toolchain, hardware, cache state, queries and profile. Alternate baseline and candidate runs, report samples, median and p95 with run counts. Separate provider initialisation, parsing, extraction, storage and serialization. Reject gains that lose evidence.
- **Packaging drift.** Prepare an isolated locked dependency cache, then build and replay without network access. Exercise installed binaries on every supported release target with empty application caches. See the [earlier Cargo cache failure](../../../.friction/active/2026-12-07-isolate-locked-release-cache.md).
- **Permanent dual paths.** Differential execution belongs in tests. Cut over one language or consumer per reversible PR. Remove each superseded path and temporary comparator once its independent labels pass. Keep the smallest regression fixtures.

## Migration plan

Follow milestones A–D in the [epic](../../../specs/implementation/tree-sitter-language-expansion.md). Start with Zig production code and a compact fixture through public entry points. Run focused build and smoke checks while wiring the first slice. Use the same approach for Rust and the consumer cutovers. After the architecture settles, compare an installed predecessor and candidate on isolated caches, then deliberately offer the predecessor cache to the candidate. Verify same-size edits, ignore changes and linked worktrees in one live server. Run [Rust checks](../../../docs/development.md), [source verification](../../../docs/rust-verification.md) and the [selected-source scenario](../../../benchmarks/selected_stdio.py) at qualification.

Rollback the affected registration and bundle together. Restore the preceding installed binary with its compatible namespace and prove it can ignore newer records. Rebuild derived data on demand without editing source files or deleting unrelated caches. A failed provider trial retains the pinned supplier. A failed language trial leaves that language lexical-only. A changed public scope requires explicit review before resuming.

## Open questions

- Which release targets and size, latency and memory ceilings apply at qualification? Freeze these before comparing builds.
- Can a curated provider preserve local JS/TS grammar variants and the pinned Rust runtime without a second ABI? Resolve in D if qualification compares suppliers.
- Does the walker serve both Zig and Rust while keeping exact evidence and bounded work? Use the actual diffs and independent onboarding exercise in D.
