# Compare Tree-sitter use with jCodeMunch

Use the same developer actions to compare the systems. Focus on the boundary between language-specific extraction, indexed results, exact source retrieval, refresh after an edit, and optional relationship evidence.

## Published architecture

jCodeMunch documents language-specific extraction into shared symbol records, file-based incremental indexing, and exact symbol source retrieval from cached byte spans. Separate operations return file ranges and bounded context. Its JavaScript, TypeScript and TSX registrations use distinct grammar coverage as applicable. A stored-content hash check verifies the indexed source. Testing live-worktree freshness requires a separate edited-source case and recording whether each tool refreshed. The upstream internal parse and walk counts are unknown unless measured or published for the pinned runtime. [Architecture](https://github.com/jgravelle/jcodemunch-mcp/blob/db5c9e2ab8c831e6b1e776f696bb0379441e57ac/ARCHITECTURE.md#parsing-and-symbol-extraction) · [Retrieval](https://github.com/jgravelle/jcodemunch-mcp/blob/db5c9e2ab8c831e6b1e776f696bb0379441e57ac/SPEC.md#retrieval-semantics) · [Language support](https://github.com/jgravelle/jcodemunch-mcp/blob/db5c9e2ab8c831e6b1e776f696bb0379441e57ac/LANGUAGE_SUPPORT.md)

Astrograph already registers language-specific declaration extraction and keeps original byte evidence. It can reuse indexed declarations and also performs syntax work on verified current source when following relationships. The observed three caller parses for two connections are the first target. Compare request-local reuse and indexed facts using independently implemented changes and the repository clean-room process.

## First observable checks

An original three-file fixture contains a JavaScript export `isPreviewVisible`, a TypeScript module that imports it, and `README.md` documenting `workspace-preview`. On the installed Astrograph 2.1.0 binary, the JS file outline identified the function and checkout-wide symbol search did not. The connected jCodeMunch runtime indexed the JS and TS modules and returned the JavaScript function on symbol search. Astrograph lexical search found the Markdown text with an explicit include, while the subsequent range read rejected the extension. The connected jCodeMunch runtime skipped the Markdown file in its observed configuration, so the subsequent read also had no file to open. These checks identify handoff cases for the epic. They leave version-matched performance, other configurations and post-edit comparison open.

## Evidence required to finish the epic

- Pin both tool versions and fixture revisions. Use the same source and edit with independent expected locations, equivalent response budgets and a recorded refresh policy. Compare the selected identity, exact bytes and coordinates, active destination, ambiguity, coverage and bounded output through each tool's normal entry points.
- Use the original and retargeted Restart cases, an ordinary JS/TS import with a same-name decoy, and a frontend text file. Verify cold, unchanged and edited requests. Repeat the agreed workflow on the .NET milestone's C# solution.
- Count Astrograph reads, parses, full tree walks or reuse where relevant to each proposed improvement. Separate caller parses from destination work and record response bytes. Leave unobserved competitor counts unknown.
- Record each decision in the existing parity inventory. Keep an existing path when verified evidence meets the workflow. Adopt a change only with merged code, a public-entry regression and a demonstrated reduction in repeated work or a newly completed developer action. Defer a change with the missing evidence and a clear revisit condition.
- Close the epic after the frontend and .NET stories ship, the comparison is recorded, and its verified improvements have landed. Broader latency and coding-agent comparisons can follow. Python remains optional.
