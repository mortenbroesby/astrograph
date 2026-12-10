## 1. Carry scoped text search into a current source range

- [x] Reproduce the scoped Markdown discovery followed by a rejected range read in both adapters.
- [ ] Implement the explicit scope on the shared exact range path and expose it in the CLI and MCP arguments. Update the exact stdio schema assertion for the optional argument.
- [ ] Verify identical UTF-8 bytes and CRLF coordinates, live edits, linked checkouts and retry bounds. Exercise malformed and nonmatching scopes, ignored paths, symlinks and non-text input.
- [ ] Confirm plain-text requests take the range path without Tree-sitter parsing. Obtain independent candidate verification and required CI.
- [ ] Merge and replay the installed product. Record evidence in the frontend epic.
