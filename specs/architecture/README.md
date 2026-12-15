# Architecture

[Core principles](core-principles.md) guide design choices. The [decision log](adrs.md) records significant choices with their context, rationale, and consequences.

## Technical vision

Given “What happens when I press Down on the last row?”, Codex should be able to start with the checkout and finish with a cited explanation of the button, adapter, navigation decision and state update. Codex chooses the next question. The Rust retrieval layer owns the evidence for each answer.

The same evidence should help an agent change the behavior and verify the result. A discovered declaration, use site or exact range should support the next operation without repeating discovery. Keep the scope and evidence visible so the agent can expand only the steps it needs. Judge the full journey on correct patches, tests and regressions, total tokens and elapsed time, and developer interventions under equal conditions with native tools and supported alternatives. [Product priorities](../roadmap.md#priorities-for-agent-effectiveness) · [Benchmark protocol](../implementation/benchmarks.md#permanent-competitive-qualification)

1. **Discover.** Search current checkout members and return bounded candidates. Preserve their paths, source ranges and match reasons so the caller can choose among similar handlers. Today the server supports lexical search and declaration selection in TypeScript and Python.
2. **Follow.** From a selected source site, identify the relationship kind and resolve the binding through supported local imports and re-exports. A confirmed step carries the referring expression and destination. A computed or ambiguous step ends at a documented source site. Extend verified relationships when an investigation identifies a missing step.
3. **Read and cite.** Let the caller expand selected evidence to exact bytes. Count metadata and excerpts against the serialized budget. A caller can assemble a multi-step explanation by repeating these operations and can see which evidence was omitted.
4. **Repeat after an edit.** Recheck checkout membership and the source identities that justified each hop, including intermediate re-exports. Reject stale selections. Fresh discovery can then follow a different destination even when the original endpoint bytes still match.

Use the existing per-checkout stdio process, Rust search and verified reads as the starting point. How relationships are stored and whether an outline improves discovery are decisions for measured trials. The shipped scoped occurrence read recovers matching sites in an eligible file with bounded context. The shipped binding operation verifies a supported local named import from a use site to the exported declaration. The [local interface plan](agent-interfaces.md) compares CLI, typed MCP and bounded traversal against ordinary Codex use. [Discovery diagnosis](../../openspec/changes/archive/2026-11-29-diagnose-behavior-discovery/proposal.md) · [First relationship slice](../../openspec/changes/verify-local-import-step/proposal.md)

## Token efficiency

Spend tokens in two places deliberately. During discovery, rank candidates and fetch source only for the selected steps. During response assembly, encode repeated rows once with a typed column schema and send row values compactly. Compare formats on identical evidence, including notices and outer MCP framing. Use a named tokenizer for model-visible text and count follow-up reads, retries and tool schemas in the full journey. A cheaper response only improves daily use when Codex still produces a correct cited answer. [MUNCH delivery proposal](../../openspec/changes/compact-search-results/proposal.md)

## From checkout to answer

A local Rust process serves one selected repository to an agent over MCP stdio. Each client starts its own process. Each server scans live membership and shares content-addressed SQLite records across processes by default. Give the benchmark driver access to the same retrieval logic as the adapter so it can distinguish engine cost from client behavior.

| Boundary | Owns | Contract with the next stage |
| --- | --- | --- |
| Workspace and source reader | Root, worktree identity, ignore rules and live bytes | Accept repository-relative paths inside the selected root. Fingerprint the bytes actually read, including uncommitted edits. |
| Language analysis | Declarations, signatures, source intervals and later reference evidence | Emit records tied to one file fingerprint. Mark unsupported or incompletely parsed files. |
| Retrieval | Exact lookup, lexical candidates and later optional semantic or relationship expansion | Return ranked evidence identifiers, match reasons and coverage. Keep exact matches distinguishable from inferred candidates. |
| Response assembly | Deduplication, excerpts, citations and encoded response size | Choose the smallest evidence for the requested detail. Reserve room for provenance and omission indicators. |
| Client adapter | Protocol, tool descriptions, request validation and capabilities | Keep client registration and usage counters at the boundary. Given the same checkout, query and budget, CLI and MCP callers receive equivalent source evidence independent of agent identity. |

For cross-file navigation, language analysis identifies import and use sites with their syntax ranges. Retrieval verifies which binding a site refers to in the selected checkout, including any supported alias or re-export. Response assembly preserves the supporting site and resolution status within budget. After an edit to an intermediate re-export, fresh traversal must verify the path again even if the endpoint files are unchanged. [Behavior-tracing design](../../openspec/changes/trace-frontend-behavior/design.md)

Use these boundaries to diagnose failures. Check which evidence the engine could verify, what the adapter delivered, what the agent used, and whether the answer or patch passed its independent checks. Preserve the request and outcome at each step so a reviewer can reassess the diagnosis when a fixture, grader or implementation changes. [Acceptance scenarios](../implementation/acceptance.md) · [Benchmark scoring](../implementation/benchmarks.md#score-and-decide)

Dependency direction runs from adapters through retrieval to immutable source records. Language analysis has no knowledge of MCP. SQLite population runs after response delivery. Live checkout membership and source bytes determine eligibility for reuse. Worktree and edit isolation passed. The owner chose default indexing after reviewing the mixed timing results. An explicit scan-only mode remains available. The local semantic trial deferred vector retrieval. A watcher or shared daemon requires its own benchmark decision. [Client handoff](../../benchmarks/local-index/client-journey/README.md) · [Semantic trial](../../benchmarks/semantic-trial/README.md)

[Research behind the design](../../comparisons/retrieval.md) · [Runtime invariants](../implementation/README.md)
