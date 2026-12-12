# Search and verify source

To identify files that import one module before editing it, call
`find_module_importers` with a literal checkout-relative `path` or run
`find-module-importers PATH`. Each row shows the exact quoted specifier and its
coordinates for a supported static named import, including type-only and unused
bindings. Local workspace package imports additionally include the exact current
manifest export evidence. The lookup verifies the destination in the active
checkout using current source, and reports unresolved files and bounded
response omissions.

`find-references` and MCP `find_references` use the same verified binding
analysis. For a C# declaration, supply the explicit `prepared` record. It
binds compiler evidence to a chosen project, build context and current
checkout. Reference lookup reads current source on disk. A stale
preparation leaves declaration and source reads available. See the [CLI
guide](cli.md#retrieval-options) for the preparation record.

For a direct C# interface relationship, use `find_implementations` with a
symbol ID ending in `#interface` and the same preparation record. It returns
only reverse compiler implementation edges whose current class source contains
the exact bound interface in its explicit base list. The result is bounded to
complete rows and reports `partial` or `unavailable` evidence when preparation,
freshness, coordinates, or the response budget prevent a complete answer.

Imported uses through a literal installed local workspace export
include the exact current manifest export as `package_export` evidence. A valid
manifest retarget moves the uses to the new declaration. Unresolved workspace
links are reported as partial coverage. Unused imports yield no use sites.

To connect another MCP client, configure it to run the absolute
path to `target/release/astrograph` with the arguments `serve --root` followed
by the absolute path of the worktree you want to search. No target repository
configuration or generated index is required. The experimental `search_code`
tool ranks small source excerpts and returns file paths, inclusive one-based line numbers and zero-based UTF-8 byte offsets. Slicing the file bytes from `start_byte` up to (excluding) `end_byte` reproduces the excerpt for that read.
The server recursively searches the supplied checkout at any directory depth. A
monorepo package, a linked worktree and a plain source directory all use the
same entry point. No application name, package manager or `src` layout is required.

A lexical query that includes `test` or `tests` can return a bounded run of assertions from a matching JavaScript or TypeScript test. The ranked excerpt must contain a distinct literal `test` or `it` title. Astrograph uses the inline callback to select consecutive direct `expect` matchers through the first supported awaited `waitFor` block, when present. Later polls can check a different outcome. The normal excerpt remains when an unrecognized statement follows the first assertion. Selection uses syntax and title words. It cannot verify runtime test bindings. When the title or assertion span is ambiguous, unsupported, or too large, the normal excerpt remains.

For ordinary implementation queries, a ranked Python passage can instead include a
complete overlapping `if` or `while` condition and its one direct statement when
tree-sitter confirms the branch, all original query terms remain, and the exact
whole-line source fits the original excerpt's byte and line limits. The original
lexical file order and matched terms are retained. Ambiguous branches, multiple
direct statements, syntax errors, explicit expression queries, and oversized
branches keep the ordinary excerpt.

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

For a named relative TS/TSX import, use
`follow_import({"path":"panel.tsx","name":"usePanel","use_line":12,"max_result_bytes":4000})`.
The explicit one-based use line verifies the local binding together with the
import and destination in the active checkout. Eligible synchronous direct
functions with one final static object return also provide its exact statement
under `returned_object.return`. Conditional or multiple returns, async functions,
generators, reassigned functions, spreads, computed keys and accessors do not
provide returned-object evidence. Unsupported or ambiguous bindings remain
unresolved. No use line means ordinary import navigation without return evidence.

The full response includes the destination excerpt. If it exceeds the serialized
MCP result budget, a compact resolved response retains the import, use site,
destination coordinates and exact return, sets `destination.excerpt_omitted`
and `budget_truncated` to `true`, and omits the repeated import inside
`returned_object`. The destination coordinates still cover the whole declaration;
the return coordinates cover only the quoted statement. If the compact response
also exceeds the budget, the response is unresolved with `budget_truncated: true`.
The budget includes JSON escaping and the content envelope. Retry with a larger
budget on the same connection to recover the evidence. Automatic search
continuations remain behind the `ASTROGRAPH_CONTROL_SOURCE=1` experiment flag;
explicit import lookup requires no flag.

When you know the file and lines, call
`read_source({"path":"src/search.rs","start_line":20,"end_line":28})` in a current
source build. For a frontend text result, pass the same explicit include, for example
`include:"**/*.md"`. This returns exact current bytes, one-based inclusive line numbers
and half-open byte offsets. It respects checkout ignore rules and the existing
source and response size limits (512 KiB per file, 4096 bytes per excerpt).
Without an include it accepts the default source formats used by search; an explicit
include also selects matching text formats. Unsupported extensions,
symlinks and paths outside the checkout are unavailable. If the requested slice cannot be returned
whole, the response gives a reason without partial source.

A range with a verified TSX handler can include an optional `citations.control`
location for the associated intrinsic button. It covers the complete element
when the label and handler are already in the returned range and the control adds lines beyond the handler citation.
Dynamic labels, ambiguous associations, clipped elements and tight response
budgets omit the control citation. Earlier source and relationship evidence
follows the existing response rules.

Use `search_code({"query":"selectPear","mode":"declarations"})` for a case-sensitive
registered JavaScript, TypeScript, C# or Python checkout-wide declaration lookup without a path. CLI uses
`astrograph search selectPear --mode declarations`. Both accept an optional
checkout-relative include glob (`--include` in CLI). Ignore rules still apply.
Results include duplicate names in source order within
each file, with paths sorted across files. Functions, methods, classes, types,
interfaces, enums and simple variable bindings (including arrow callbacks) are
supported for TS/TSX. Python reuses the outline subset: module-level functions
and classes and direct named class methods, including decorators and async
definitions. Python methods report `parent` class names. Nested Python definitions
are excluded. Python parses current bytes on every request without a cache.
Choose a method by path and `parent`, then open its inclusive lines with
`read_source`. For example, choose `settle_order` owned by `Beta`. MCP compact and auto
formats fall back to JSON for owned methods so the owner survives.

Use `mode: "symbols"` (or `astrograph search "invoice exporter" --mode symbols`)
to rank partial names in the same declaration scope. Case-sensitive exact names
rank first. Complete identifier-word matches rank ahead of prefixes. Ties use
checkout-relative path and declaration byte offset. The response includes exact
current source coordinates and the `match_count`, `hits_omitted`,
`budget_truncated`, and `source_coverage` fields.

A declaration span starts at the captured syntax node. For a variable,
that starts at its name. An import alias or call site needs a lexical search.
Files with syntax errors and matching declarations over 4096 bytes
yield partial coverage. A complete scan reports `match_count` before row and byte
limits. `hits_omitted` discloses dropped matches and `budget_truncated` identifies
serialized byte omissions. Partial scans omit the exact count. One retained hit
under partial coverage leaves uniqueness unverified. A complete missing-name
search reports zero. Exact excerpts and coordinates stay together when whole rows
are dropped. Use declaration mode to assess ambiguity. MCP publishes match
counts and omissions in `structuredContent` alongside the hit rows.

When you know the file and declared name, use
`find_declaration({"path":"routes/[id].ts","name":"load"})` in a current source
build, or `astrograph find-declaration 'routes/[id].ts' load`. The path is literal,
so brackets do not select a different file. This reads and parses current source
using the same registered JavaScript, TypeScript, C# or Python traversal described above, without an index lookup or
searching unrelated file contents. Names match source spelling exactly and are
case-sensitive. It returns `resolved` for one match, `ambiguous` for multiple
matches, `missing` for none in supported parsable source, or `unresolved` with a
reason when the file is unavailable, unsupported or unparsable. A miss describes
only the extractor’s supported forms, not every possible language binding.
Imports, destructuring patterns, loop iteration bindings and computed method
names are outside this lookup’s scope.

Results include `match_count`, `source_coverage` and up to ten `hits` in source
order with the same exact byte and line coordinates as declaration search.
Checkout containment, symlink exclusions, ignore rules and the 512 KiB file and
4096-byte excerpt limits apply. `hits_omitted` identifies evidence omitted by row
or excerpt limits. `max_result_bytes` counts the complete serialized tool result,
including escaped content; `budget_truncated` identifies budget omissions.
Counts and ambiguity survive evidence truncation. Repeat the lookup after edits
to obtain current matches; this operation does not retain a selection handle.

The Astrograph Codex launcher exposes `find_declaration` alongside search,
selected reads, import following, call hierarchy and source range reads.
For a supported named JS/TS function, request
`get_call_hierarchy({"repo":"/absolute/checkout","symbol_id":"ui.ts::selected#function","direction":"callees","depth":1})`.
The default direction remains `callers`. Outgoing results contain the selected
function's exact `source` and a `callees` row per direct call, in source order.
Each row has an exact `call_site`; resolved rows also have an exact `destination`.
A verified named destination includes a reusable `selection` when its exact
declaration can be represented. If extra selections would exceed the existing
CLI or MCP response limit, the adapter omits those selections and preserves
the verified source evidence that fits.
Pass that value unchanged as the next outgoing query's `symbol_id` to continue
from the verified declaration. A stale or shifted selection is rejected, while
name-only ambiguity remains unchanged.
Unresolved rows carry a reason and no destination. Local declaration identity,
immutable aliases and direct relative named imports are supported. Calls owned
by nested functions are excluded. Member dispatch, mutable bindings, ambiguous
imports and unavailable destinations remain unresolved; this is static evidence,
not proof that a call executes. Selection by name must identify one function.

The CLI equivalent is `direct-callees SYMBOL`, using the active checkout selected
by `--root`; pass `member_target.symbol_id` from `read-source` verbatim to retain
an exact declaration selection.

Hierarchy queries read current source and recheck analysed files before returning.
Outgoing queries analyze the selected file and its candidate destinations.
Retargeting an import changes only that checkout's result. The existing bounds
remain: depth one, 512 KiB per file, 2000 eligible files, 16 MiB total source,
1000 call sites, 256 KiB combined call expressions and 1 MiB JSON result.
Analysis budget exhaustion gives partial coverage and a reason; the response's
`limits` and `skipped_files` describe the supported subset. Repeat declaration
lookup and hierarchy requests after edits to obtain current evidence.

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

Read `structuredContent.source_coverage` to distinguish `complete` from
`partial`. A partial result also includes a text notice. Coverage describes
observed reads of eligible files during this search. Ripgrep ignore rules,
hidden paths and unsupported extensions define the scope. Hit and excerpt
limits still apply to a complete scan.

`outline_directory` keeps declaration browsing as its default. Set
`view: "layout"` (or use `outline-directory --view layout`) to list visible
immediate files and directories with exact checkout-relative paths. A complete
walk reports `visible_files` per row and `entry_count` for the whole layout.
Layout uses the same ignore, containment, symlink and traversal bounds and
reports response row omissions separately from incomplete coverage.

### Following a named TypeScript re-export

`follow-import` and MCP `follow_import` can follow one explicit relative
named re-export to a verified function declaration. A resolved route cites
the import, the intermediate export and the final function. MCP direct callees
also report the call site and the same intermediate and final source. Linked
checkouts use their own current module bytes. Ambiguous destinations, type-only
bindings, wildcard exports and further re-export hops cannot establish this
route.

### Following a call through a local workspace export

`trace-call-path`, MCP `trace_call_path` and MCP direct callees can follow a
named import through an exact literal export subpath of an installed local
workspace package to a directly exported ESM function. Results include
`package_export` evidence with checkout-relative manifest coordinates. The
active checkout supplies both the installed link and the current manifest.
An unavailable link, external or ambiguous target, conditional or wildcard
map, or unsupported destination remains unresolved.

`find-call-impact` and MCP `find_call_impact` use the same verified workspace
export resolution in reverse. Each complete workspace hop carries the exact
call, declaration and `package_export` manifest evidence, and a retargeted
manifest affects only the checkout where it changed.

### Comparing a verified call chain

`compare-call-chain PATH ENTRY` (MCP `compare_call_chain`) compares a uniquely
selected supported entry from pinned local `HEAD` to the current file bytes.
One direct relative named import with an explicit source extension can resolve
its callee declaration independently in each snapshot. A named import through
one literal local workspace export can also report a redirect, with a
`package_export` excerpt on each endpoint. The commit proves the historical
workspace mapping and source. The current checkout provides the verified
installed workspace link. Historical ignore rules and package scope come from
the pinned revision. A tracked historical installation ancestor, a matching
TypeScript path mapping or a TypeScript base URL makes a package comparison
partial. TypeScript workspace comparisons require bundler resolution, either
configured directly or selected by the Preserve module mode. Disabled package
export resolution also makes the comparison partial. Added, removed and unambiguous return redirects retain
exact before/after call and destination endpoints. Edits
that only move coordinates are unchanged. The result exposes the bound
`before_revision`, versioned source identities and a partial-coverage reason when
unsupported, ambiguous, divergent or bounded analysis prevents a complete
classification.

Pass the optional integer `max_result_bytes` (320 through 4294967295) to cap
the compact UTF-8 JSON result, including metadata and escaped text. The
JSON-RPC envelope and newline are outside this count. When only a ranked
prefix fits, the result sets `structuredContent.budget_truncated` and includes
a text notice. Source coverage is reported independently.


### Finding changed symbols

`changed-symbols PATH` (MCP `compare_changed_symbols`) compares supported named
TypeScript and Python functions, including direct Python methods, between the
active checkout's immutable local `HEAD` and its current live bytes. A row is
`added`, `removed`, or `modified` and contains the declaration's owner when
applicable plus versioned coordinates, source identity, and exact excerpt.
Coordinate-only movement is unchanged. Changed duplicate owner/name groups are
withheld and reported through partial source coverage; oversized declaration excerpts
retain coordinates and report `excerpt_omitted`. The whole response, including
the MCP envelope, is bounded by `max_result_bytes` and whole rows are retained.

### Comparing multi-file change impact

`compare-change-impact` (MCP `compare_change_impact`) discovers eligible Git-visible
JS/TS paths changed from one pinned local `HEAD`. Each changed named function includes
exact before and after declaration evidence and verified direct or second-hop caller
routes for each available side. Verified routes cover same-file calls, supported
immutable aliases, and explicit relative named imports. Each version uses its own
source and resolver inputs. The comparison accepts up to 256 distinct JS/TS paths across
its inventories, visits fewer than 4,096 live traversal entries, and reads up to
16 MiB of source per version.
Unsupported, unavailable, ambiguous, or
response-bounded evidence is reported as partial and unverified routes are omitted.
`max_depth` accepts 1 or 2, and `max_result_bytes` bounds the complete serialized
response including the MCP envelope.
