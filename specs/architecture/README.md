# Architecture

[Core principles](core-principles.md) guide design choices. The [decision log](adrs.md) records significant choices with their context, rationale, and consequences.

## From checkout to answer

A local Rust process serves one selected repository to an agent over MCP stdio. Each client starts its own process. Each server scans live membership and shares content-addressed SQLite records across processes by default. Give the benchmark driver access to the same retrieval logic as the adapter so it can distinguish engine cost from client behavior.

| Boundary | Owns | Contract with the next stage |
| --- | --- | --- |
| Workspace and source reader | Root, worktree identity, ignore rules and live bytes | Accept repository-relative paths inside the selected root. Fingerprint the bytes actually read, including uncommitted edits. |
| Language analysis | Declarations, signatures, source intervals and later reference evidence | Emit records tied to one file fingerprint. Mark unsupported or incompletely parsed files. |
| Retrieval | Exact lookup, lexical candidates and later optional semantic or relationship expansion | Return ranked evidence identifiers, match reasons and coverage. Keep exact matches distinguishable from inferred candidates. |
| Response assembly | Deduplication, excerpts, citations and encoded response size | Choose the smallest evidence for the requested detail. Reserve room for provenance and omission indicators. |
| Client adapter | Protocol, tool descriptions, request validation and capabilities | Keep client registration and usage counters at the boundary. Given the same checkout, query and budget, CLI and MCP callers receive equivalent source evidence independent of agent identity. |

For proposed cross-file navigation, language analysis identifies import and use sites with their syntax ranges. Retrieval verifies which binding a site refers to in the selected checkout, including any supported alias or re-export. Response assembly preserves the supporting site and resolution status within budget. After an edit to an intermediate re-export, fresh traversal must verify the path again even if the endpoint files are unchanged. [Behavior-tracing design](../../openspec/changes/trace-frontend-behavior/design.md)

Dependency direction runs from adapters through retrieval to immutable source records. Language analysis has no knowledge of MCP. SQLite population runs after response delivery. Live checkout membership and source bytes determine eligibility for reuse. Worktree and edit isolation passed. The owner chose default indexing after reviewing the mixed timing results. An explicit scan-only mode remains available. The local semantic trial deferred vector retrieval. A watcher or shared daemon requires its own benchmark decision. [Client handoff](../../benchmarks/local-index/client-journey/README.md) · [Semantic trial](../../benchmarks/semantic-trial/README.md)

[Research behind the design](retrieval-research.md) · [Runtime invariants](../implementation/README.md)
