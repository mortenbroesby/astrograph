## Why

Astrograph already uses a language registry for declaration extraction. Retrieval still has separate paths for parsing fresh source, inspecting syntax and assembling evidence. A Python implementation query can parse one selected file twice. The optional TSX control extension also puts a narrow use case into the generic source-read flow.

## What changes

- Reuse syntax within a request for the same verified source bytes.
- Keep language-specific extraction behind the existing language rules, with common source selection and evidence delivery across CLI and MCP.
- Prefer indexed facts and exact source ranges when they can answer a request without another parse.
- Keep optional relationship enrichment at a clear boundary so ordinary reads can remain range reads.
- Use Restart as one regression alongside Python, JavaScript and other supported source workflows.

## Capabilities

The first refactor preserves public retrieval behavior. Later changes that alter source coverage or presentation need their own capability delta.
