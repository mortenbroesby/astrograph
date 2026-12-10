## 1. Carry scoped text search into a current source range

- [x] Reproduce the scoped Markdown discovery followed by a rejected range read in both adapters.
- [x] Implement the explicit scope on the shared exact range path and expose it in the CLI and MCP arguments. Update the exact stdio schema assertion for the optional argument.
- [x] Verify identical UTF-8 bytes and CRLF coordinates, live edits, linked checkouts and retry bounds. Exercise malformed and nonmatching scopes, ignored paths, symlinks and non-text input.
- [x] Confirm plain-text requests take the range path without Tree-sitter parsing. Obtain independent candidate verification and required CI.
- [x] Merge and replay the installed product. Record evidence in the frontend epic.

The implementation merged in [#626](https://github.com/mortenbroesby/astrograph/pull/626).
The locked install from `415c0ba62c3c86cbaffe6e3613c82b5f7c8ebc91`
replayed the original and edited Markdown ranges through CLI and MCP.
The exact-head verification also exercised UTF-8/CRLF byte positions,
linked checkout isolation, invalid scopes and coordinates, ignored and
symlinked files, and bounded retries. The instrumented Markdown request
made zero Tree-sitter parse calls. Separate TypeScript outline controls
reported one parse on each adapter.
