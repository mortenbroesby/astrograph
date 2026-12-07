## Why

Astrograph already extracts declarations from registered Tree-sitter grammars. Oxc still owns filename classification, lexical evidence selection and the analysis behind verified JavaScript and TypeScript relationships. Removing Oxc makes the grammar registration the source of parsed syntax across navigation and retrieval.

## Outcome

Ship Astrograph with no direct or transitive Oxc crates in its locked dependency graph. Use grammar-specific Tree-sitter queries and shared source locations for symbol discovery, outlines, excerpts and relationship candidates. Continue to verify supported destinations by binding identity and report relationships outside the implemented scope explicitly. Keep exact source evidence and the existing CLI and MCP workflows.
