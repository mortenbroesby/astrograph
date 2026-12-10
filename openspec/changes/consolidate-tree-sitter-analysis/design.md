## Reference architecture

jCodeMunch describes a registry of language-specific extraction rules feeding a shared symbol catalog. Exact symbol source uses stored byte spans, plain file reads use line ranges, and bounded context bundles compose symbol and relationship evidence. Astrograph uses the same broad separation with its own requirement to serve and verify the active worktree. [Architecture](https://github.com/jgravelle/jcodemunch-mcp/blob/main/ARCHITECTURE.md#parsing-and-symbol-extraction) · [Retrieval](https://github.com/jgravelle/jcodemunch-mcp/blob/main/SPEC.md#retrieval-semantics)

## 1. Share a fresh Python parse

`src/search.rs` can run both `enclosing_python_function` and `evidence_window` over the same fresh bytes for a single ranked Python candidate. Both construct a new parser and parse the whole source. Reuse one tree for those two decisions. Keep parse creation after ranking and byte verification. A plain read, a lexical hit without syntax-dependent enrichment and a search path that currently bypasses Python parsing should continue to avoid that work. Preserve malformed-source fallbacks, rankings, byte limits and exact coordinates.

## 2. Consolidate request-local syntax and facts

Trace declaration lookup and outline, search evidence, import resolution and call analysis on Python and at least one JS/TS workflow. Count reads, parses and tree walks in specific public requests. Share the parsing or already projected facts only where the same source snapshot is consumed repeatedly. Keep language-specific semantics behind the existing registration and reuse coordinates from the same bytes. Compare live retargeting and same-name decoys before moving a consumer.

## 3. Separate exact retrieval from optional enrichment

Keep raw source ranges and indexed symbol retrieval usable without understanding buttons, handlers or frameworks. Evaluate verified relationships as an explicit enrichment or continuation over exact evidence. Use a JSX control, a Python function and a non-UI cross-file case. Preserve behavior needed by the supported journeys before removing a special path. Draft #618 is held pending this reassessment.

## 4. Qualify recurring work

Distinguish cold extraction, reuse on unedited source and work after an edit. Use operation counts first to confirm the removed work, then measure end-to-end effects on representative requests. Keep exact checkout identity, byte coordinates, coverage and bounded responses as acceptance conditions. Process-wide tree retention or incremental editing is a separate decision if request-local reuse leaves a demonstrated gap.
