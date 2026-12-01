# Search and verify source

To connect another MCP client, configure it to run the absolute
path to `target/release/astrograph` with the arguments `serve --root` followed
by the absolute path of the worktree you want to search. No target repository
configuration or generated index is required. The experimental `search_code`
tool ranks small source excerpts and returns file paths, inclusive one-based line numbers and zero-based UTF-8 byte offsets. Slicing the file bytes from `start_byte` up to (excluding) `end_byte` reproduces the excerpt for that read.
The server recursively searches the supplied checkout at any directory depth. A
monorepo package, a linked worktree and a plain source directory all use the
same entry point. No application name, package manager or `src` layout is required.
Lexical search recognizes common frontend, .NET, Rust, Python, Go, JVM and other source extensions by default. For other text formats or a narrower search, pass a
checkout-relative glob such as `{"query":"audit","include":"**/*.rs"}` or
`{"query":"FROM","include":"**/Dockerfile"}`. Ignore rules, symlink exclusions,
UTF-8 validation and size limits apply to these requests too.

For additional literal sites in a file already discovered, use
`search_code({"query":"focusKey","mode":"occurrences","path":"demos/canvas-tv/remote-pad.tsx","limit":10})`.
The query is case-sensitive and single-line; each matching line yields a site in
source order with up to six surrounding lines on either side. Multiple matches
on one line count as one site, and contexts may overlap. The path must be one
eligible checkout-relative source file; hidden, ignored, symlinked and unsupported
files are excluded. The normal 512 KiB file, 4096-byte excerpt, ten-row and
serialized result limits apply. Coverage is partial if a file cannot be read;
`occurrences_omitted` reports sites omitted by the row or excerpt limit. Budget truncation is reported
separately. This is literal evidence, not import or binding resolution.

Use `search_code({"query":"selectPear","mode":"declarations"})` for a case-sensitive
TS/TSX declaration lookup. Results include duplicate names in source order within
each file, with paths sorted across files. Functions, methods, classes, types,
interfaces, enums and simple variable bindings (including arrow callbacks) are
supported. A declaration span starts at the captured syntax node. For a variable,
that starts at its name. An import alias or call site needs a lexical search.
Files with syntax errors and matching declarations over 4096 bytes
yield partial coverage. The same result budget applies in either mode.

To verify a declaration across edits, use `mode: "selections"` and pass its
opaque `handle` to `read_selected` in the same server session. Selection rows
contain paths and coordinates without excerpts. A current read returns the exact
source. A changed, missing, ignored, expired or foreign selection returns
`stale` with no excerpt. The server retains its last 32 generated selections.

See the [Nemlig trial](../benchmarks/nemlig-refactor/README.md) for the question,
client configuration and scoring criteria.

For successful stdio searches, the first text item contains the JSON hit array by
default (also `format: "json"`). Request `format: "compact"` for a MUNCH/1
`gen1` table whose decoded object has a `hits` array; `format: "auto"` chooses
it only when the complete serialized tool result is at least 15% smaller than
JSON for the same rows. Clients can decode it with the [MUNCH specification](https://github.com/jgravelle/jcodemunch-mcp/blob/42935709115e8b74b0b5f33164360785912c79e4/SPEC_MUNCH.md).
The server falls back to JSON when the pinned decoder cannot preserve a value,
or when an empty compact result cannot fit the byte budget. The format may
therefore vary even for an explicit compact request; inspect the text header.
See the [stdio fixture and measurements](../benchmarks/compact-search-results.md).

A client that reads structured results receives the same search evidence in
`structuredContent.hits` for JSON or `structuredContent.packed_hits` for a
MUNCH/1 result. The packed string retains its format header. Text and
structured representations share the same ranked rows and coordinates.

Read `structuredContent.source_coverage` to distinguish `complete` from
`partial`. A partial result also includes a text notice. Coverage describes
observed reads of eligible files during this search. Ripgrep ignore rules,
hidden paths and unsupported extensions define the scope. Hit and excerpt
limits still apply to a complete scan.

Pass the optional integer `max_result_bytes` (320 through 4294967295) to cap
the compact UTF-8 JSON result, including metadata and escaped text. The
JSON-RPC envelope and newline are outside this count. When only a ranked
prefix fits, the result sets `structuredContent.budget_truncated` and includes
a text notice. Source coverage is reported independently.
