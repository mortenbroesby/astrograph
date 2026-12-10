## Scope and implementation

Use the existing source reader, ignore checks, byte validation and response shaping. An optional `--include` or MCP `include` selects the named path using the same checkout-relative glob semantics as lexical search. Without a scope, preserve current default source eligibility. A scope mismatch yields an unavailable result before reading. An invalid scope is an argument error. Additional text formats take the range path without syntax analysis.

Reuse the shared matching and read mechanisms. Keep source live for each request and carry the same include when following a retry range.

## Evidence

A synthetic CRLF README containing a workspace-preview flag is discovered under an explicit include through CLI and MCP and then rejected by both current source-range adapters. Verify the repaired path with unchanged, edited and linked-checkout inputs, tight response bounds and negative controls for ignored paths, symlinks, invalid encodings and scope mismatch.
