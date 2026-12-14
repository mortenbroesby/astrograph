## A. Implement Zig in the production declaration engine

- [x] A.1 Pin and register a compatible Zig grammar with explicit dialect identity for eligible paths. Route it through the production lazy provider and check that grammar acquisition failures are visible and isolated.
- [x] A.2 Implement the shared scope walker and checked records. Add Zig rules for top-level named functions, direct top-level const bindings to struct, union or enum expressions, and direct named functions in those containers as methods. Exclude local declarations and test blocks. Carry invalid or partial outcomes through to callers.
- [x] A.3 Wire Zig through existing named lookup, exact and ranked search, file and directory outline, preparation and MCP selection. Use the same records in cached and uncached paths.
- [x] A.4 Run a focused build and smoke checks from production entry points as the route lands. Use compact labelled fixtures for ownership, source order, independent original-byte spans, malformed syntax, valid empty, excluded items, prepared versus cold, and a stale selection after an edit.

See [Zig implementation and evidence](https://github.com/mortenbroesby/astrograph/pull/716). See D for both installed targets.

## B. Implement Rust through the same engine

- [x] B.1 Pin and register a compatible Rust grammar and language-owned rules. Reuse the Zig provider, walker and checked-symbol boundaries. Revisit a shared boundary if the two implementations expose a gap.
- [x] B.2 Cover file-level named functions, structs, enums and methods in the specified inherent impl scope. Preserve the unsupported-extension control when replacing the previous Rust negative fixture. Use focused fixtures for multiple owners, generic impls, trait exclusions, nested functions and macros.
- [x] B.3 Smoke the advertised operations on fixtures and a pinned Astrograph checkout. Verify exact source for a real inherent method, ambiguity, same-size edits and invalid syntax.

See [Rust implementation and exact-source evidence](https://github.com/mortenbroesby/astrograph/pull/718).

## C. Migrate remaining consumers and retire superseded paths

- [x] C.1 Move existing grammar constructors behind the lazy provider as their consumers migrate. Preserve per-operation casing, compound suffixes, module modes and declaration-file semantics. Test ambiguous registration rejection, unsupported paths and no grammar load for unrelated lexical requests.
- [x] C.2 Adapt existing query captures to checked records. Compare Python and C# separately against the predecessor and independently labelled decorators, nested classes, overloads and excluded fields. Migrate JS, JSX, TS and TSX with their existing repairs, comment ranges, validation and tool visibility.
- [x] C.3 Migrate remaining callers and parser consumers. Preserve existing source, range, ranking, budget, selection, excerpt, caller and prepared C# controls.
- [x] C.4 Migrate remaining preparation and cache readers and writers together. Exercise predecessor entries, changed rules, corruption, invalid syntax, interruption and rollback. Remove superseded routing, callbacks and temporary comparators once their independent labels pass.

See [catalogue #720](https://github.com/mortenbroesby/astrograph/pull/720) and [checked projections #721](https://github.com/mortenbroesby/astrograph/pull/721).

## D. Qualify the settled architecture

Use the [#746 comparison pins](../2026-12-15-consolidate-tree-sitter-analysis/comparison.md#prepared-lookup). See [installed costs](../2026-12-15-consolidate-tree-sitter-analysis/comparison.md#installed-resource-evidence), [provenance and compatibility](../../../../specs/implementation/tree-sitter-language-expansion.md#installed-grammar-qualification) and [rollback](../../../../docs/declaration-support.md#upgrade-and-rollback). The D.4 and D.6 evidence remains in force.

See [installed evidence](../../../../engineering/backlog/458.md#production-language-expansion) and the [operation matrix, contribution exercise and rollback procedure](../../../../docs/declaration-support.md).

- [x] D.1 Pin the installed predecessor, targets, lockfile, build profile and labelled source revisions. Agree numeric cost tolerances before the qualification comparison. Reproduce the predecessor's Zig and Rust outline gaps. Prove a wrong owner, shifted byte and stale excerpt fail the checker.
- [x] D.2 Inventory pinned grammar licences, notices, generated sources, scanners, ABI, patches, target builds and toolchain constraints. Keep the pinned bundle as the control. If comparing another supplier, record subset selection, duplicate runtimes, transitive dependencies and the first incompatible input.
- [x] D.3 Build from an isolated prepared dependency cache. Replay fresh installed binaries offline on release targets with empty user caches and untrusted grammar lookalikes in the checkout. Verify all registrations eagerly in release checks and exercise an incompatible grammar, absent field and invalid query.
- [x] D.4 Replay independently scoped Zig, Rust and existing-language cases and the mixed journey under default and constrained budgets, with valid, malformed and interrupted inspection, linked worktrees and edits. Record retrieval, actual client-visible evidence, ordinary agent choices and citation correctness separately.
- [x] D.5 Compare installed and compressed size, clean build time, cold start, peak memory, parse counts and cold, warm and edited latency against the tolerances. Separate CLI startup from persistent MCP. Record the grammar supplier decision.
- [x] D.6 Have an independent contributor exercise another language as a test-only registration. Record files changed, common code edits required and the first failed capability. Reassess the shared walker if reuse is unproven.
- [x] D.7 Publish the supported operation matrix, exclusions, contributor instructions and rollback evidence. Recheck installed merged builds and link independent reviews and merged evidence from [#458](../../../../engineering/backlog/458.md). Archive after verified completion.

## Offline native replay

- [x] `qualify-offline-native-declarations` · [Native logs, independent verification and installed squash](../../../../engineering/backlog/458.md#production-language-expansion). Both hosts exercised CLI and persistent MCP offline. Preparation wrote eight records then reused all eight.
