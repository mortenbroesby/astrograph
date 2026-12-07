## Context

The pinned Python edit changes one of two same-named methods in unrelated classes and renames a top-level function. The TypeScript edit changes a string in a named function while leaving its neighbour alone. Current installed CLI and MCP can retrieve exact excerpts from either checkout separately.

## Decisions

Pin the active checkout's local committed HEAD once and reuse the strict regular-blob and size-bound logic from call-chain comparison. Compare against source loaded through the existing guarded reader, and recheck the live bytes before returning. Use one shared computation for both adapters.

Use the current registered declaration extractor and identify an eligible declaration by kind, exact name and owning class, when present. Compare each unambiguous declaration's exact source bytes. An edit outside a declaration can move its coordinates without changing that declaration. Include direct Python methods and module-level Python and TypeScript functions from the registered scope. Ambiguous changed groups disclose partial coverage without attributing uncertain evidence to a particular declaration. A comparison requires regular supported content in both versions of the file.

Use deterministic ordering and an encoded response bound. Keep whole changed rows and report omission. For a declaration larger than the excerpt bound, provide exact coordinates with an explicit excerpt omission.

## Verification

Replay the pinned independent labels and exact versioned source through installed CLI and MCP. Cover an unchanged linked checkout, a line shift, repeated same-owner names, and a response too small for a complete row. Preserve all earlier native tool observations.
