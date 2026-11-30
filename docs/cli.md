# CLI command reference

Run `astrograph --version` to print the installed version. The npm 2.0.0 release supports `--version` and `serve --root ABS`. To try `--help` and the three retrieval commands before the next npm release, [build Astrograph from source](development.md).

| Command | Arguments and result |
| --- | --- |
| `astrograph search QUERY` | Search the checkout for keywords or identifiers. Quote a query containing spaces. |
| `astrograph occurrences PATH SYMBOL` | Find case-sensitive literal matches for `SYMBOL` in the file at `PATH`, relative to the checkout root. |
| `astrograph follow-import PATH NAME` | Resolve a local TypeScript import in `PATH`. Use the name bound in that file, including its alias if it has one. A resolved result includes the import and destination. An unresolved result includes a reason. |
| `astrograph serve --root ABS` | Start the MCP server over standard input and output for the checkout at absolute path `ABS`. See [client setup](installation.md). |

## Retrieval options

| Option | Meaning |
| --- | --- |
| `--root DIR` | Select the checkout to read. Defaults to the current directory. |
| `--limit N` | Return up to N hits for search or occurrences. Accepts 1–10 and defaults to 5. |
| `--max-result-bytes N` | Cap the JSON response size before its final newline. The minimum is 320 bytes. |
| `--` | Treat remaining arguments as literal values, including values starting with a dash. |

For example, `astrograph search --limit 3 -- --debug` passes `--debug` as the search query and returns at most three hits.

## Reading results

Each retrieval command prints one JSON object. Search and occurrences return `hits` and `source_coverage`. Each hit includes a path, an excerpt, inclusive line numbers and a half-open UTF-8 byte range. Check `budget_truncated` to see whether the byte budget omitted evidence.

An empty search or unresolved import exits successfully. Invalid arguments and retrieval failures exit with status 2 and print a diagnostic to standard error.
