# CLI command reference

Run `astrograph --version` to print the installed version. `search`, `occurrences`, `follow-import` and `--help` are available from npm 2.1.0 on macOS, or in a [current source build](development.md). npm 2.0.0 supports only `--version` and `serve --root ABS`.

| Command | Arguments and result |
| --- | --- |
| `astrograph search QUERY` | Search the checkout for keywords or identifiers. Quote a query containing spaces. |
| `astrograph occurrences PATH SYMBOL` | Find case-sensitive literal matches for `SYMBOL` in the file at `PATH`, relative to the checkout root. |
| `astrograph follow-import PATH NAME` | Resolve a local TypeScript import in `PATH`. Use the name bound in that file, including its alias if it has one. A resolved result includes the import and destination. An unresolved result includes a reason. |
| `astrograph find-declaration PATH NAME` | Find a case-sensitive declared source name in one literal TS/TSX path. Available in a [current source build](development.md). |
| `astrograph find-references PATH NAME` | Find verified identifier uses of a current named JS/TS function and directly resolved relative named imports. Available in a [current source build](development.md). |
| `astrograph read-source PATH FIRST LAST` | Read exact source at one-based inclusive lines `FIRST` to `LAST` in a checkout-relative file. Available in a [current source build](development.md). |
| `astrograph serve --root ABS` | Start the MCP server over standard input and output for the checkout at absolute path `ABS`. See [client setup](installation.md). |

## Retrieval options

| Option | Meaning |
| --- | --- |
| `--root DIR` | Select the checkout to read. Defaults to the current directory. |
| `--limit N` | Return up to N hits for search or occurrences. Accepts 1–10 and defaults to 5. |
| `--max-result-bytes N` | Cap the JSON response size before its final newline. The minimum is 320 bytes. |
| `--` | Treat remaining arguments as literal values, including values starting with a dash. |

For example, `astrograph search --limit 3 -- --debug` passes `--debug` as the search query and returns at most three hits.

For a root beginning with a dash, use `--root -checkout` or `--root=-checkout`. Put `--` before literal positional values, for example `astrograph read-source --root -checkout -- -file.rs 1 3`. Numeric limits and line numbers are parsed by clap; malformed values exit 2 with a diagnostic.

## Reading results

Each retrieval command prints one JSON object. Search and occurrences return `hits` and `source_coverage`. Each hit includes a path, an excerpt, inclusive line numbers and a half-open UTF-8 byte range. Check `budget_truncated` to see whether the byte budget omitted evidence.

When tracing a handler, distinguish the module import from the identifier used by the component. For example, a file can import `flip` and also declare a component parameter named `flip`. The CLI command `astrograph follow-import Control.tsx flip` looks up the module import. To check which binding a particular line uses, call the MCP tool on a [current source build](development.md) with the checkout-relative path, name and line, for example `follow_import({"path":"Control.tsx","name":"flip","use_line":3})`. If that line invokes the component parameter, the tool returns `unresolved`. Cite the destination as the handler implementation only when the use-site lookup confirms it.

`read-source` returns the exact current bytes, including line endings, with their line and byte ranges. If the file is ignored or unavailable, the range is invalid or the result exceeds the budget, it returns an `unresolved` reason without source. Ask for a smaller range when needed.

`find-declaration` returns `resolved`, `ambiguous`, `missing` or `unresolved`. It reports the total `match_count` for readable, parsable supported source and up to ten exact declaration `hits` in source order. A missing result applies only to the existing extractor’s supported declaration forms. An unresolved result includes a reason and no source. `source_coverage` is partial when source is unavailable or matching excerpts exceed the limit. `hits_omitted` and `budget_truncated` disclose omitted evidence; ambiguity and the count survive truncation. `--limit` applies only to search and occurrences.

`find-references` and MCP `find_references` share live binding analysis. For MCP,
pass `repo` identifying the active checkout and `symbol_id` such as
`src/worker.ts::run#function`. The response includes the selected declaration
in `source`, `reference_count` (returned rows), and `references`. Each complete
row contains an exact identifier `site`, `kind` (`local` or `imported`), and an
`import` endpoint for an imported use. The coordinates refer to current bytes;
open the site with the range reader. Shadowed names, properties, declarations
and uses of separate aliases do not count. An alias initializer can count. Reads
and writes refer to the same lexical binding when its function value changes.

Coverage is `supported_subset` or `partial`, never a claim about all runtime
uses. `skipped_files`, `unresolved_import_files`, `coverage_reason` and
`references_omitted` explain incomplete evidence. Unsupported or ambiguous
selections fail explicitly. Reexports, default/namespace imports, package and
CommonJS resolution are outside this subset. The query inherits the hierarchy's
source, AST and import-analysis limits. At most 1000 complete rows are returned
in path and byte order. The default response budget is 16,384 bytes, with a
1 MiB ceiling; MCP counts its escaped content envelope. A smaller
`max_result_bytes` / `--max-result-bytes` preserves a complete-row prefix and
reports partial coverage even when no rows fit. If selection metadata cannot
fit, the response omits it and asks for a larger budget. `--limit` is unsupported
for references. Direct caller lookup remains a separate operation.

An empty search, unresolved declaration, unresolved import or unresolved source read exits successfully. Invalid arguments and retrieval failures exit with status 2 and print a diagnostic to standard error.
