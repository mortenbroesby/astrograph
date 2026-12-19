# CLI command reference

Run `astrograph --version` to print the installed version. The commands below are available from npm 2.5.0 on macOS and from a [current source build](development.md). npm 2.1.0 includes `search`, `occurrences` and `follow-import`. npm 2.0.0 supports only `--version` and `serve --root ABS`.

Astrograph 2.3.0 added support for [Zig](zig.md) and [Rust declarations](rust-declarations.md).
Rust covers file-level functions, structs, enums and direct inherent methods for
simple type names with optional generic arguments. Zig covers file-level functions,
direct const-bound struct/union/enum types and direct methods. Owners distinguish
same-name methods. Trait impls, nested Rust items and macro-generated items are
excluded. These operations identify declarations only. They do not resolve calls or imports in Zig or Rust.

| Command | Arguments and result |
| --- | --- |
| `astrograph search QUERY` | Search the checkout for keywords or identifiers. Quote a query containing spaces. Use `--mode declarations` for an exact registered JavaScript, TypeScript, C#, Python, Zig or Rust declared name, or `--mode symbols` to rank partial names in that declaration scope. |
| `astrograph prepare-index` | Refresh the JavaScript, TypeScript, C#, Python, Zig and Rust declaration cache immediately. The command reports `written`, `reused`, `unprepared`, and complete or partial coverage. CLI and MCP source requests start [bounded preparation](local-index.md) automatically after delivering the first answer. |
| `astrograph reset-index` | Invalidate reusable records for one current prepared checkout. Reports `reset`, `stale`, or `unavailable`. The next source request starts rebuilding automatically. |
| `astrograph list-prepared` | List automatically and manually prepared local checkout roots from the private cache after a restart. Results are deterministic and bounded. Unavailable or incomplete roots remain visible with their status. The command lists the configured cache independently of any supplied checkout root. |
| `astrograph occurrences PATH SYMBOL` | Find case-sensitive literal matches for `SYMBOL` in the file at `PATH`, relative to the checkout root. |
| `astrograph follow-import PATH NAME` | Resolve a local TypeScript import in `PATH`. Use the name bound in that file, including its alias if it has one. A resolved result includes the import and destination. One supported explicit relative TypeScript re-export also returns its exact intermediate source. An unresolved result includes a reason. |
| `astrograph find-declaration PATH NAME` | Find a case-sensitive declared source name in one literal JavaScript, TypeScript, C#, Python, Zig or Rust path. |
| `astrograph find-call-impact TARGET` | Discover upstream callers within two verified JS/TS calls of one current function symbol ID. |
| `astrograph compare-change-impact` | Compare all changed named JS/TS functions between one pinned local `HEAD` and the active checkout, including bounded verified routes for each available version. |
| `astrograph direct-callees SYMBOL` | Discover verified direct callees of a current function symbol ID, including exact call-site and destination evidence. Resolved callee rows may include a `selection`; pass it verbatim to continue through that exact declaration. For an exact declaration selection, pass the `member_target.symbol_id` returned by `read-source`. |
| `astrograph trace-call-path SOURCE TARGET` | Trace a shortest verified JS/TS call path between function symbol IDs. |
| `astrograph compare-call-chain PATH ENTRY` | Compare one verified same-file, relative-import or local workspace export call chain between committed `HEAD` and current bytes, reporting exact added, removed and unambiguous redirected links. |
| `astrograph changed-symbols PATH` | Compare supported TypeScript and Python functions and direct Python methods in one tracked file between committed `HEAD` and current bytes. Reports exact versioned declaration evidence and bounded omissions. |
| `astrograph find-references PATH NAME` | Find verified identifier uses of a current named JS/TS function including direct imports and uses through one explicit relative named TypeScript re-export. |
| `astrograph find-module-importers PATH` | Find bounded direct ESM named import statements resolving relatively or through a verified local workspace export to the current checkout-relative module at `PATH`, including unused bindings and exact import/manifest evidence. |
| `astrograph outline-file PATH` | Browse declarations in a known JS/TS, C#, Python, Zig or Rust file. |
| `astrograph outline-directory PATH` | Browse declarations under a directory. Use `.` for the checkout root. |
| `astrograph read-source PATH FIRST LAST [--include GLOB]` | Read exact source at one-based inclusive lines `FIRST` to `LAST` in a checkout-relative file. An explicit `--include` uses the lexical search glob to open additional text formats such as Markdown; ignore and symlink rules still apply. |
| `astrograph serve --root ABS` | Start the MCP server over standard input and output for the checkout at absolute path `ABS`. See [client setup](installation.md). |

## Try the commands

Run these from the checkout you want to explore. Substitute paths and names from your own code.

Search for a name, list its uses as text, or follow its import.

```sh
astrograph search calculate
astrograph occurrences src/view.ts calculate
astrograph follow-import src/view.ts calculate
```

Inspect declarations, references, calls and source lines.

```sh
astrograph outline-file src/view.ts
astrograph find-references src/view.ts render
astrograph trace-call-path 'src/entry.ts::dispatch#function' 'src/pay.ts::charge#function'
astrograph find-call-impact 'src/pay.ts::charge#function'
astrograph read-source src/view.ts 4 12
```

## Retrieval options

| Option | Meaning |
| --- | --- |
| `--root DIR` | Select the checkout to read. Defaults to the current directory. |
| `--mode lexical\|declarations\|symbols` | Search mode. The default is lexical. Declaration mode matches case-sensitive source names; symbols ranks ordered identifier-word and prefix matches. |
| `--include GLOB` | Optional checkout-relative search glob, for example `src/**/*.ts`. Ignore rules still apply. Quote shell metacharacters. |
| `--limit N` | Return up to N hits for search or occurrences. Accepts 1–10 and defaults to 5. Outlines accept 1–1000 entries and default to 100. |
| `--max-result-bytes N` | Cap the JSON response size before its final newline. The minimum is 320 bytes. |
| `--` | Treat remaining arguments as literal values, including values starting with a dash. |

For example, `astrograph search --limit 3 -- --debug` passes `--debug` as the search query and returns at most three hits.

For a root beginning with a dash, use `--root -checkout` or `--root=-checkout`. Put `--` before literal positional values, for example `astrograph read-source --root -checkout -- -file.rs 1 3`. Numeric limits and line numbers are parsed by clap; malformed values exit 2 with a diagnostic.

## Reading results

Each retrieval command prints one JSON object. Search and occurrences return `hits` and `source_coverage`. Each hit includes a path, an excerpt, inclusive line numbers and a half-open UTF-8 byte range. Check `budget_truncated` to see whether the byte budget omitted evidence. An explicit lexical test query, for example `astrograph search "tests async missing converter"`, can return assertions from the matching test. Ordinary Python implementation queries may return a complete overlapping condition and its single direct action when that bounded syntax evidence fits the original excerpt limits; ambiguous or oversized branches retain the ordinary excerpt. [Lexical evidence scope](retrieval.md).

`astrograph search settleOrder --mode declarations` and MCP
`search_code({"query":"settleOrder","mode":"declarations"})` share the checkout-wide
declaration extractor. C# supports classes and direct class methods, including
methods in nested classes. Python supports module-level functions and classes
and direct named methods, including decorated and async definitions.
Python methods include a `parent` class name; nested definitions are excluded.
Matches sort by relative path, then declaration byte offset,
before limiting. Call sites, differently cased names and ignored files are excluded.
Use `--include '[[]id].ts'` to scope to the literal bracketed filename `[id].ts`.
A complete scan reports `match_count`, including matches hidden by the row limit
or serialized byte budget. `hits_omitted` discloses dropped matches, and
`budget_truncated` identifies byte omissions. `source_coverage: "partial"` means
some supported source could not be inspected or quoted, so no exact count is
reported. One retained row does not establish uniqueness under partial coverage.
A complete missing-name search returns zero hits and `match_count: 0`, exiting 0.
Open a chosen hit with `read-source PATH FIRST LAST`. MCP also offers selections
and `read_selected` to reject stale source after edits. Known-file
`find-declaration PATH NAME` uses the same supported subsets in one literal file.
For example, search `settle_order` in declaration mode, choose the row with
`parent: "Beta"`, then open its path and inclusive lines with `read-source`.

`compare-call-chain PATH ENTRY` and MCP `compare_call_chain` compare the
supported direct calls from one unique JS/TS entry against the pinned local
commit. The comparison follows the existing same-file chain and can show a
redirect through one relative named import with an explicit source extension
or one named import from a literal local workspace package export. Each changed
row carries exact versioned call and destination evidence. Workspace redirects
include each version's export manifest. The historical mapping comes from the
pinned commit, using current installed placement to identify the workspace
package. Line shifts alone leave relationships unchanged. The result marks
incomplete coverage when a binding is unavailable, pairing is ambiguous, or the
response is truncated. Conditional exports, re-export chains and dynamic calls
are outside this comparison scope.

When tracing a handler, distinguish the module import from the identifier used by the component. For example, a file can import `flip` and also declare a component parameter named `flip`. The CLI command `astrograph follow-import Control.tsx flip` looks up the module import. To check which binding a particular line uses, call the MCP tool with the checkout-relative path, name and line, for example `follow_import({"path":"Control.tsx","name":"flip","use_line":3})`. If that line invokes the component parameter, the tool returns `unresolved`. Cite the destination as the handler implementation only when the use-site lookup confirms it.

`read-source` returns exact current bytes, including line endings, with their line and byte ranges. An optional `--include GLOB` (MCP: `include`) applies the same checkout-relative scope as lexical search and permits additional text formats; without it, default source eligibility is unchanged. Failed reads return `unresolved` with a reason and metadata. For an eligible read rejected at EOF or the 4,096-byte excerpt limit, `retry_range` gives the longest prefix of complete lines from the requested start. Use the same path, scope and those inclusive line numbers in the next request. For an otherwise valid range rejected by the serialized response budget, `retry_range` instead gives the longest whole-line prefix that fits the same adapter and byte limit, including JSON escaping and metadata. No coordinates are returned when the first complete line cannot fit. Hints use the current source snapshot. CLI and MCP can suggest different end lines because they encode responses differently. EOF and excerpt-limit hints still require the next request to satisfy its serialized budget. MCP `read_source` shares this behavior.

Verified handler connections can include a `citations` object with copyable `path:line` or `path:first-last` locations for the `handler`, `local_binding`, `import`, `return`, and any retained `member_target`. An optional `citations.control` covers the complete intrinsic button when its literal label and verified handler are in the returned range and the control adds source lines beyond the handler citation. Dynamic labels, ambiguous handlers and clipped elements omit that citation. Paths are relative to the current checkout. The renderer preserves source, connections, member selections and omission markers. When space is tight it drops the control citation first, then falls back to the existing return-only or unlabelled response.

For a verified TSX handler that directly calls a static returned member, an optional `member_target` identifies the member, declared function `name`, checkout-relative `path`, and exact line and byte coordinates. Reopen its body with the range reader. It uses the returned property's identifier binding, including explicit properties such as `act: execute`. Computed accesses, member reads, reassigned or ambiguous values, and unsupported declarations receive no target. Under a tight response budget, member targets are dropped before existing handler connections. To follow this exact declaration's outgoing calls, copy `member_target.symbol_id` into MCP `get_call_hierarchy` as `symbol_id`, set `direction` to `callees`, and set `repo` to the active checkout. A resolved outgoing callee row may likewise provide `selection`; copy that value unchanged into the next outgoing lookup. These exact IDs identify a declaration by its byte range and the current file contents in that checkout. After an edit, reopen the evidence to get a current ID. The name-only ID still resolves when the declaration is unique.

`find-declaration` returns `resolved`, `ambiguous`, `missing` or `unresolved`. It reports the total `match_count` for readable, parsable supported source and up to ten exact declaration `hits` in source order. A missing result applies only to the existing extractor’s supported declaration forms. An unresolved result includes a reason and no source. `source_coverage` is partial when source is unavailable or matching excerpts exceed the limit. `hits_omitted` and `budget_truncated` disclose omitted evidence; ambiguity and the count survive truncation. `--limit` is unsupported for `find-declaration`.

`find-references` and MCP `find_references` share live binding analysis. For MCP,
pass `repo` identifying the active checkout and `symbol_id` such as
`src/worker.ts::run#function`. The response includes the selected declaration
in `source`, `reference_count` (returned rows), and `references`. Each complete
row contains an exact identifier `site`, `kind` (`local` or `imported`), and an
`import` endpoint for an imported use. The coordinates refer to current bytes;
open the site with the range reader. Shadowed names, properties, declarations
and uses of separate aliases do not count. An alias initializer can count. Reads
and writes refer to the same lexical binding when its function value changes. A
literal local workspace export also includes exact manifest
`package_export` evidence on imported rows.

In a current source build, TypeScript workspace references, incoming calls,
outgoing calls and impact report `package_export.resolution`. A
`source_workspace` result follows a declared dependency without an installation.
An `installed_workspace` result also verifies the installed link to that member.
Neither proves a runtime loader can execute TypeScript. The importer must be
the root package or a workspace member with a `dependencies` entry of `*` or
`workspace:*`. The root workspace array can list literal directories and
trailing `/*` patterns (128 patterns and 128 expanded directory entries).
A same-name optional dependency prevents verification. The package name
must be unique and the subpath must export a literal
`.ts` or `.tsx` source file. Conditional exports, competing installations
and unsafe links leave the import unresolved. When a TypeScript importer has
a tsconfig, it must use bundler resolution (explicitly or via `module: preserve`).
Matching `paths` aliases, `baseUrl` or disabled package exports prevent verification.

Coverage is `supported_subset` or `partial`, never a claim about all runtime
uses. `skipped_files`, `unresolved_import_files`, `coverage_reason` and
`references_omitted` explain incomplete evidence. Unsupported or ambiguous
selections fail explicitly. Starting in 2.4.0, a use through one verified explicit
relative named TypeScript re-export includes the forwarding statement in
`reexport`. When coverage is partial, check `next_step`. For example, use
`astrograph search hook --include 'shared/**/*.ts'` to locate additional
candidates and inspect their bindings. An empty partial result cannot rule out uses.
Star exports, longer re-export chains, default/namespace imports, external
package and CommonJS resolution are outside this subset. The query inherits the hierarchy's
source, AST and import-analysis limits. At most 1000 complete rows are returned
in path and byte order. The default response budget is 16,384 bytes, with a
1 MiB ceiling; MCP counts its escaped content envelope. A smaller
`max_result_bytes` / `--max-result-bytes` preserves a complete-row prefix and
reports partial coverage even when no rows fit. If selection metadata cannot
fit, the response omits it and asks for a larger budget. `--limit` is unsupported
for references. Direct caller lookup remains a separate operation.

For C#, pass `--prepared RECORD` or the MCP `prepared` argument. Choose a record
from a trusted OCI preparation with the SDK and restored dependencies in an
immutable image. Capture the container's actual image identity and runtime
settings. Index the source with networking disabled, without mounted paths
and without privileged mode. The captured working directory must match
the root URI in the SCIP artifact.
Keep the record and SCIP file outside the source snapshot. Run
`scip-dotnet` 0.2.14 against the selected project after restore and record the
source inputs that the isolated preparation received. Use the same input
inventory before and after generation.

The JSON record uses this version-one shape. Use lowercase BLAKE3 hex for
the artifact and file digests.

```json
{
  "version": 1,
  "checkout": "/absolute/active/checkout",
  "project": "src/App/App.csproj",
  "producer": "scip-dotnet@0.2.14",
  "position_encoding": "utf16",
  "build_context": {
    "image": "sha256:<digest of the restored OCI image>",
    "network": "none",
    "mounts": 0,
    "privileged": false,
    "workdir": "/work"
  },
  "complete": true,
  "compilation_succeeded": true,
  "scip": "app.scip",
  "artifact_blake3": "<digest of app.scip>",
  "source_files": [
    {"path": "src/App/App.csproj", "blake3": "<digest>"}
  ]
}
```

Include every regular file in the live snapshot except repository metadata
at the root. The example's file list is abbreviated. Paths are relative to
the checkout. An artifact path may be absolute or relative to the record.
The prepared lookup checks at most 2,000 files, 16,000 entries and 64 MiB of
input bytes. Additional, changed or missing inputs require a new
preparation. Include imported configuration outside the checkout in an
optional `build_inputs` array with the same digest fields and canonical
absolute paths. These files are checked by digest and stay out of reference
results. Record `compilation_succeeded` as false when the preparation
cannot establish a successful compile. Exact rows can still be available
with partial coverage. A reference request reads the preparation and
current source without running the compiler.

An empty search, unresolved declaration, unresolved import or unresolved source read exits successfully. Invalid arguments and retrieval failures exit with status 2 and print a diagnostic to standard error.

`trace-call-path SOURCE TARGET` accepts symbol IDs such as
`src/entry.ts::dispatch#function` and `src/pay.ts::charge#function`. The MCP tool
`trace_call_path` takes `repo` (the active checkout), `source_symbol_id`,
`target_symbol_id`, optional `max_depth` and optional `max_result_bytes`.
CLI options are `--max-depth` and `--max-result-bytes`; `--limit` is unsupported.
Both endpoints must select an unambiguous supported current named function.

A `verified` result contains an ordered `path`, `hop_count`, and the selected
`source` and `destination`. Each hop includes `source_id`, `destination_id`,
and exact `source`, `call_site` and `destination` endpoints: checkout-relative
path, inclusive lines, half-open UTF-8 byte offsets and excerpt. Open any endpoint
with `read-source` / `read_source`. Selecting the same function at both ends
returns a verified zero-hop path. Declaration IDs survive a header-only shift;
coordinates always refer to current bytes. Peer files with identical bytes
remain distinct destinations.

Breadth-first search chooses the shortest verified route within the supported
static subset; equal-length routes order outgoing edges by destination path and
call byte offset. Visited declaration spans terminate cycles. This is the
hierarchy's direct-call subset: immutable named function bindings, direct
identifier calls, immutable aliases and named imports of directly exported
functions. A supported literal subpath of an installed local workspace package
also cites its exact `package_export` manifest source on the matching hop.
Reexports, default and namespace imports, CommonJS, dynamic dispatch and runtime
execution proof are outside the path tool's supported subset.

`not_found` means the reachable supported search was exhausted. `incomplete`
includes a reason and an empty `path`: endpoints could not be resolved, a
reachable destination was unsupported/unavailable, source changed, or a depth,
analysis or response limit stopped the query. A verified route proves its own
edges within this subset, not the absence of unsupported runtime routes.
The maximum depth is 1–8 (default 4). Each request discovers sources once,
shares hierarchy analysis budgets, reuses parsed file snapshots across hops,
and rechecks their bytes before publication. Source limits are 512 KiB per
file, 2000 eligible files and 16 MiB total. Analysis shares four million AST
visits, 16,384 candidate edges, 1 MiB retained labels (1024 bytes each), 16
importer configuration directories and 32,768 import directory entries.
Combined returned path source evidence is limited to 256 KiB.

The default response budget is 16,384 serialized UTF-8 bytes with a 1 MiB hard
ceiling. MCP includes content escaping and its result envelope. If complete
path evidence cannot fit, `budget_truncated` is true and the result is
`incomplete` with no path; retry with a larger budget. Valid queries with
`verified`, `not_found` or `incomplete` results exit 0. Invalid arguments exit 2.

`find-call-impact TARGET` accepts one symbol ID, for example
`astrograph find-call-impact 'src/pay.ts::charge#function' --max-depth 2`.
MCP `find_call_impact` takes `repo`, `symbol_id`, optional `max_depth` (1–2,
default 2), and optional `max_result_bytes` (minimum 320, default 16384, hard
maximum 1 MiB). Both adapters share the live hierarchy analyzer and snapshots.

For example, in `function setup() { pay(); onClick(() => pay()) }`, the first
call supplies a named route from `setup`. The second appears separately in
`anonymous_sites` on both impact adapters and incoming MCP `get_call_hierarchy`.
Each row has a `call_site` and the nearest `callback`, with checkout-relative
paths, byte spans, lines and source excerpts. These sites cover the selected
function itself, even at depth two. They supply no evidence that a handler
ran or that its enclosing function called the target. Passing `pay` as a
value can still appear in references.

Named evidence takes priority. Check `anonymous_sites_omitted` for missing
whole sites and `coverage` for incomplete analysis. Sites share the 256 KiB
source allowance with named evidence. Hierarchy shares 1,000 sites across both
kinds and measures its 1 MiB limit after MCP escaping. Impact includes up to
1,000 anonymous sites. A compact, truncated reply can omit the collection.

JS/TS caller hierarchy, references and impact each allow 16 million AST
visits by default. If discovery exceeds 2,000 eligible files
or 16 MiB of source, a valid selection returns partial coverage.
Check `coverage`, `reason` (or `coverage_reason`) and `next_step` before
treating an empty result as evidence. When known, `skipped_files` and
`unresolved_import_files` identify files to inspect, including consumers
above 512 KiB. Each list shows up to 32 relative paths and 4 KiB of path
bytes. `diagnostic_paths_omitted` flags examples dropped to preserve space
for verified evidence. References can skip bindings proven unrelated to
the selected name. Correct the import or reduce the file size and retry.

An empty caller list with `incomplete` status cannot establish absence.
When analysis stops early, `stopped_at` identifies inspection of the selected
file (`target`) or discovery of its callers (`callers`). Check the retained
routes, then search likely directories with `search --include` and inspect
the bindings. Depth one still requires caller discovery.

For an explicit one-off retry after AST visit exhaustion, use
`astrograph find-call-impact 'src/pay.ts::charge#function' --unlimited-ast-visits`
or set MCP `unlimited_ast_visits` to `true`. This removes the 16 million visit
cap for one request and can increase CPU time. Omission or `false` keeps the
default. File, byte, edge, resolution, depth and response limits still apply.

The target is excluded from its own impact, including cycles. Callers appear in
breadth-first order. Ties follow caller path, declaration span and call offset
while walking upstream. Each caller retains one shortest complete route.

Every hop includes exact current caller declaration, call site and destination
declaration. A hop through a verified literal local workspace export
also includes exact `package_export` manifest evidence. Impact supports JS/TS
named functions, direct identifier calls, immutable aliases, direct relative
named imports and verified workspace exports. It also follows one explicit
relative named TypeScript re-export and includes both `import` and `reexport`
evidence on that hop. Passing a function as a callback can produce a reference
without establishing a call.
Unsupported or unavailable relationships make coverage `partial`. A complete
bounded search reports `supported_subset`, including an empty caller list.
Shared analysis bounds apply once per request. Source evidence is limited to
256 KiB across routes. Analysis limits retain verified routes from the available
snapshots. Response limits omit whole routes from the end and set
`budget_truncated`. An interrupted analysis retains its `reason` even when
output is also omitted. Concurrent source changes discard all routes and
require a retry. Open evidence with `read-source` or MCP `read_source`.

### File and directory outlines

`outline-file PATH` (MCP: `outline_file`) accepts a literal checkout-relative
JS/TS, C#, Python, Zig or Rust path. Rows contain `name`, `kind`, `parent` (syntactic owning class or type for methods),
`path`, one-based inclusive `start_line`/`end_line` and half-open UTF-8
`start_byte`/`end_byte`. Use a row's lines with `read-source` (`read_source`) to open
current source. Outlines read fresh source on each call.

The supported subset is top-level named functions and classes, function-valued
JS/TS variable bindings, direct callable fields in named top-level JS/TS classes,
and direct named class methods (including constructors,
accessors and Python decorated methods) for JS/TS and Python. C# outlines
include classes and direct methods, including nested classes. Zig and Rust use
the declaration subsets linked above, with Rust visibility and function modifiers
retained and leading docs and attributes excluded. JS/TS and Python
exclude nested declarations and dynamic method keys. A field such as
`total = () => 42` appears as a method under its class. Only identifier keys
with direct arrows or function expressions qualify. Parentheses and TypeScript
wrappers such as `as` and `satisfies` preserve the initializer. Data fields,
private or quoted fields and callbacks inside calls, objects or conditionals
are excluded. JS/TS export
prefixes and Python decorators are
outside declaration byte spans. A range read returns complete lines and is
subject to the existing 4096-byte excerpt limit.

`--limit` defaults to 100 outline rows (1–1000); `--max-result-bytes` defaults to
16384 (minimum 320, with a hard cap of 65536). MCP uses `limit` and
`max_result_bytes`. Budgets include the serialized MCP envelope and retain only
whole rows in source order.
`entry_count` reports the supported declarations before limiting;
`entries_omitted`, `budget_truncated` and `source_coverage: "partial"` identify
omissions. `resolved` with zero entries is a supported empty outline;
`unavailable`, `unsupported` and `invalid` distinguish source access, language and
syntax failures. Complete coverage refers to the supported subset.

`outline-directory src/widgets` and MCP `outline_directory({"path":"src/widgets"})`
recursively browse current supported declarations before you know a name.
Use `--view layout` or MCP `{"path":".","view":"layout"}` to browse the
literal checkout layout instead: rows label immediate visible files and
directories with exact checkout-relative paths. A complete walk reports
`visible_files` per row and `entry_count` for the whole layout. An incomplete
walk omits those counts. Use `.` to browse the checkout root. The declaration
view is the default. Declaration rows give their path, name,
kind, owning class (`parent`, when applicable), inclusive display lines and
half-open UTF-8 byte range. Open a declaration row with `read-source` /
`read_source`.
The supported subset follows the file outline, including C# classes and their
direct methods.
File rows follow source order. Directory rows sort by relative path, then source
position, before limiting. Existing ignore rules apply. Symlinks and literal
absolute or parent paths cannot expose source outside the checkout.

Directory traversal inspects at most 4096 walker entries, including directories
and errors. The declaration view attempts at most 32 supported files. Each
source read retains the existing 512 KiB limit. Whole rows are bounded to 100 by default (maximum 1000),
and 16384 serialized UTF-8 bytes by default (hard maximum 65536). MCP includes
its escaped result envelope. File, row and byte limits preserve a complete-row
prefix. At the traversal limit the result reports partial coverage with no
rows. Narrow the directory to continue.
`source_coverage: "partial"` and `entries_omitted` disclose omitted rows,
traversal/file limits and uninspectable supported source. `entry_count` counts
all extracted declarations only when all supported files were inspected. `budget_truncated` identifies byte omissions.
Unavailable, unsupported and invalid file inputs differ from an empty supported
outline. Directory coverage describes this bounded parser subset, not every
possible runtime declaration.
