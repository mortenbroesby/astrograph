# Design

## Read exact compiler references

Use the existing symbol discovery and reference workflow. Select a current C# declaration by full checkout-relative path and its declaration span. Resolve one compiler symbol in the selected project's SCIP document, then match uses by that full compiler symbol. Require supported position encoding, canonical relative paths and complete source evidence. Reopen each returned path with the existing source reader. Scope the result to the prepared project.

Use the published `scip` Rust crate for parsing. The pinned `scip-dotnet` 0.2.14 package omitted position encoding but emitted UTF-16 columns in the same-line Unicode control. Match that convention only for the qualified producer identified by preparation. Verify the interpreted byte span against the reopened bytes. [SCIP schema](https://github.com/scip-code/scip/blob/v0.10.0/scip.proto) · [Compiler producer](https://github.com/sourcegraph/scip-dotnet/releases/tag/v0.2.14)

## Bind the artifact to its exact inputs

Use an explicitly chosen, trusted preparation. Its record binds the artifact digest, active linked checkout, selected project, compiler and restored dependency context, and source snapshot. Start with a closed source snapshot materialized under a fixed build environment. Prove the source digests and membership from that same preparation. Project imports outside the captured context and unsupported preparation modes cause the lookup to abstain.

A successfully parsed SCIP file can omit references when compilation reports errors. Report observed prepared rows with their actual coverage. A complete absence claim also requires reliable successful-compilation evidence from the same preparation.

The fixed environment is part of the evidence scope. The artifact describes the recorded toolchain, build settings and dependencies. A plain Git commit, two file digests, the document list in SCIP and MSBuild evaluation without targets each missed relevant inputs in qualification. Ordinary reads check the existing snapshot and bounded evidence on disk. They perform no compiler execution.

The checkout comparison must detect changed source membership, including files that a compiler could see outside Astrograph's lexical ignore rules. Any optimized reuse needs the same negative control as the direct snapshot check. Exhausting an input budget gives an explicit unavailable or partial result. Retain the safe base retrieval workflow regardless of compiler evidence.

## Replay controls

The [pinned eShop case](../2026-12-15-consolidate-tree-sitter-analysis/stories/dotnet-project-binding.md) identifies the original caller and declaration. The observed project evaluated 42 compile sources and zero resolved assembly references. After running the compile target, MSBuild reported 47 compile sources, 385 resolved assemblies and 26 analyzers. Preprocessing also showed root build imports absent from the queried `MSBuildAllProjects` value. These observations exclude evaluation alone as a source of complete preparation identity. [MSBuild evaluation and target outputs](https://learn.microsoft.com/en-us/visualstudio/msbuild/evaluate-items-and-properties)

With both endpoints and Git HEAD unchanged, an original C# fixture changed the active destination by editing an imported properties file. Matching the captured inputs accepted each new artifact in its own context and rejected the stale, swapped and cross-checkout artifacts. On the full pinned eShop source fixture, a sealed build restored and indexed each checkout separately. Comparing the complete source snapshots verified that the only source change was the global import and that the fresh edited artifact omitted the original caller.
