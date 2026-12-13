# Zig declarations

The production binary links `tree-sitter-zig` **1.1.2**. Grammar acquisition is
local and lazy. Requests use only the grammars linked into the binary.
Zig uses the existing CLI and MCP tools and their existing budgets and source
freshness checks.

| Operation | CLI | MCP |
| --- | --- | --- |
| File outline | `outline-file sample.zig` | `outline_file` |
| Directory outline | `outline-directory .` | `outline_directory` |
| Named-file lookup | `find-declaration sample.zig render` | `find_declaration` |
| Exact declaration search | `search render --mode declarations` | `search_code`, mode `declarations` |
| Ranked name search | `search rend --mode symbols` | `search_code`, mode `symbols` |
| Selected source | Use the reported lines with `read-source` | `search_code`, mode `selections`, then `read_selected` |
| Default line reads | `read-source sample.zig 1 4` | `read_source` |
| Prepare declaration records | `prepare-index` | Reused by subsequent MCP searches |

Discovery covers file-level named functions and top-level `const` bindings whose
initializer is directly a `struct`, `enum` or `union`. Those containers own their
directly declared named functions. Container spans include the binding and its
semicolon. Method spans include modifiers and the function itself. Duplicate
method names retain separate owners and byte ranges. Names and evidence refer
to the original UTF-8 bytes, including CRLF line endings.

Locals, tests, nested containers, mutable bindings, opaque containers, indirect
initializers and unrelated constants are excluded. Parsing establishes syntax,
not type checking, Zig version conformance, imports or relationships. Existing
JS/TS, C# and Python extraction scopes remain language-specific. Rust now has
its own [declaration scope](rust-declarations.md). Go remains unsupported for
declaration discovery.

Malformed Zig produces incomplete evidence rather than a complete zero-row
answer. Traversal has a finite visit and scope budget; exhausting it also makes
coverage incomplete. Existing file, response and directory limits still apply.
Selections identify the entire original snapshot: a same-size edit anywhere in
the file invalidates an earlier handle and withholds its excerpt. Search again
to recover current evidence.

## Implementation and verification

`src/declarations/catalogue.rs` selects an explicit dialect for all declaration
operations. The shared lazy provider checks grammar ABI, query schema and rule
inputs once, while parsers and cursors remain request-local. Zig's rules live in
`src/declarations/registered/zig.rs`; its schema query in `src/declarations/registered/zig.scm` checks required node
kinds and fields without running a second extraction pass. The common walker
resolves kind and field IDs, opens only declared scopes, checks UTF-8 ranges and
projects the same records into outline and lookup. Established query-backed
extractors retain their presentation and scope exceptions behind checked ranges.
A test-only Python registration exercises walker reuse without language branches.

For another language, pin the grammar, add a catalogue selection and lazy
registration, provide rules and language-owned exceptions, and independently
label original fixture bytes through all advertised operations before promotion.
Grammar and rule inputs, the catalogue, shared engine, dialect and Cargo lockfile
participate in declaration cache identity. Old cache entries are ignored; source
files and unrelated cache data need no migration or deletion.

Run from the checkout root:

```sh
cargo build --locked --offline
python3 -B tests/test_zig_declarations.py -v
cargo test --locked declarations
python3 -X utf8 rust/tests/worktrees.py target/debug/astrograph FileOutlineTests.test_frozen_shared_declaration_projections -v
python3 -B benchmarks/selected_stdio.py target/debug/astrograph
```

The existing native declaration evidence entry point also runs the Zig fixture
suite with the supplied native executable. Hosted Apple Silicon and Intel
results must be collected for the committed candidate by the controller.

## Grammar provenance

- Supplier: [tree-sitter-grammars/tree-sitter-zig](https://github.com/tree-sitter-grammars/tree-sitter-zig), crate `tree-sitter-zig` 1.1.2.
- Crate VCS revision: `b670c8df85a1568f498aa5c8cae42f51a90473c0`.
- Crate SHA-256: `ab11fc124851b0db4dd5e55983bbd9631192e93238389dcd44521715e5d53e28` (Cargo.lock).
- Generated parser SHA-256: `5449f98eb876939fcb12be76891ecb0c99b78be3bfe843e140d64c680b66ae63`.
- Node schema SHA-256: `dd85513d4bf1b5f03fe6404376162b66924ee23c8b6d5a18e20d9360000be4d0`.
- Licence declared by the crate: MIT; author Amaan Qureshi. The published crate does not include a separate LICENSE file. The [upstream MIT notice](https://github.com/tree-sitter-grammars/tree-sitter-zig/blob/b670c8df85a1568f498aa5c8cae42f51a90473c0/LICENSE) is included in the repository LICENSE for distribution.
- ABI: 14, accepted by the pinned Tree-sitter 0.27.2 runtime. No external scanner or local grammar patches. The crate uses edition 2021 and declares no Rust minimum; the locked build is checked with Astrograph's Rust 1.90.0 toolchain.
- Native build uses the existing `cc` and `tree-sitter-language` dependencies. No extra Tree-sitter runtime, parser generator, external Zig compiler or separate binary is introduced.

The fixtures in `tests/test_zig_declarations.py` and the Zig Rust tests were
written originally for Astrograph; no upstream examples or excerpts were copied.
