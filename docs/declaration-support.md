# Declaration support in Astrograph 2.5.0

Use [Zig](zig.md) or [Rust](rust-declarations.md) for command examples. The same operations work across the rows below. Start with `astrograph search Calculate --mode declarations`, inspect `source_coverage` and `hits_omitted`, then use `outline-file` for ownership. A name can occur twice in one file. Use the returned path and span to distinguish the matches. In MCP, obtain a selection and call `read_selected` in the same session. If stale, search again before citing the edited source.

## Operation matrix

All rows support file and directory outlines, exact search and named-file lookup, ranked symbol search, CLI preparation, MCP selections and current source reads. Visibility depends on the operation. [The catalogue](../src/declarations/catalogue.rs) selects each additional parser use independently.

| Language | Declaration examples and limits | Other registered uses |
| --- | --- | --- |
| JavaScript, JSX | Functions, classes, methods and direct callable fields with identifier keys in named top-level classes. Data fields, computed keys and callbacks inside other expressions are excluded. Preserve CommonJS, ESM, JSX and escaped names. | JS analysis and lexical parsing |
| TypeScript, TSX | As above with declaration-file and module modes. A searchable type alias may be absent from an outline. | JS-family analysis, lexical parsing and changed symbols |
| Python | Functions, classes and methods, including decorated async methods. A function inside a method is outside the outline. | Changed symbols |
| C# | Classes and direct methods including distinct overloads. A field does not become a method. | Prepared C# analysis has its own compiler evidence requirements |
| Zig | File functions, direct file-level const bindings to structs, unions and enums, and their direct methods. Excludes test blocks and locals. | Declarations only |
| Rust | File functions, structs, enums, trait signatures and default methods, inherent and trait impl methods, and functions directly inside supported bodies. Simple generic owners are supported. Excludes qualified owners, inline modules, expression blocks and macro expansion. | Declarations only |

Plain text search and line reads remain available independently. A shared spelling establishes no call, import or cross-language edge. A parse error, unavailable registration or exhausted walk can leave coverage incomplete. A filtered search with partial coverage cannot establish absence. Repair the input, narrow the request or use a scoped range for a large declaration. A complete miss may still offer an unfiltered retry. Go remains parked. Java is outside product scope.

An empty selection list with complete coverage can mean no file was
eligible for declaration search. For a known file, try
`astrograph outline-file fare.java` to check support. To recover the
first three lines of a text file, use
`astrograph read-source fare.java 1 3 --include fare.java`.
An explicit include can make text readable without enabling a grammar.

## Adding a language

1. Pin the grammar and lockfile. Check its licence, notices, generated sources, scanner, ABI and supported builds against the linked runtime. Use the published node schema and original labelled fixtures.
2. Add a distinct [dialect](../src/declarations/dialect.rs) and catalogue entry. Register suffixes, operations, grammar constructor, kinds, required nodes and fields, queries, strategy and cache inputs. Test conflicting suffixes, casing and unrelated lexical requests. Keep acquisition local and lazy.
3. Register a language module in [registered.rs](../src/declarations/registered.rs). Follow the [Zig rules](../src/declarations/registered/zig.rs) for named containers or [Rust](../src/declarations/registered/rust.rs) for exceptional owner extraction. Verify where a rule is valid before descending. Check original bytes and tool visibility at the [projection boundary](../src/declarations/projection.rs).
4. Exercise both adapters with independent UTF-8 and CRLF labels. Include same-name owners, excluded and malformed inputs, a bounded miss, a stale selection and a sibling checkout. Run [the Rust checks](development.md), install with `cargo install --path . --locked --offline --root "$prefix"` using a prepared dependency cache, and supply the resulting binary as `ASTROGRAPH_BINARY` to the [Zig](../tests/test_zig_declarations.py) and [Rust](../tests/test_rust_declarations.py) suites. Repeat with the new cases. Verify cold, prepared, edited and rolled-back reads.

An independent contributor tried Java privately on revision `061521c120c17b33688e83194bc7da62037a630e` with tree-sitter-java 0.23.5. The change touched the manifest and lock, dialect, catalogue, module registration, two language rule files and a fixture. The existing walker, storage and adapters handled direct methods and stale selections. A negative case exposed a limit. The grammar accepted a method outside a class and the named rule emitted it with no owner. Require a member-only guard before considering that scope. No Java files or feature shipped.

Check language-specific membership even after a successful parse.
In the [constructor exercise](../comparisons/jcodemunch/languages.md#contributor-exercise)
the parser accepted a constructor named Deck inside Cabin. A parent alone
would have admitted it. Test the wrong owner, missing owner and two
legitimate overloads before exposing a new member form.

## Upgrade and rollback

Reinstall the previous reviewed binary and restart MCP. Reopen current source with fresh selections. Run `prepare-index` against the same checkout and cache, then compare exact excerpts and coverage with `ASTROGRAPH_NO_CACHE=1`. Rebuild disposable rows if necessary. Preserve the checkout and its sibling. Never treat a prepared row as proof of current source.

[Installed qualification](../engineering/backlog/458.md#production-language-expansion) used the same cache for 2.2 → 2.4 → 2.2 → 2.4. At rollback, two UTF-8 literals changed in one linked checkout. The final upgrade reused two rows there and all four in the sibling. Each step matched disabled-cache search, named source and both outlines. The earlier binary lacked complete Zig and Rust coverage. New MCP selections reopened the expected TS bytes at each step. The [comparison](../openspec/changes/archive/2026-12-15-consolidate-tree-sitter-analysis/comparison.md#historical-controls-and-disposition) covers damage and stale handles.
