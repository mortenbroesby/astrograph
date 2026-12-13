# Local interfaces for coding agents

Astrograph retrieves and verifies evidence from one local checkout. MCP over stdio is the primary client boundary. The [shipped CLI](../../openspec/specs/direct-cli-retrieval/spec.md) starts the server and offers one-shot search, occurrences and local import resolution. Keep workspace membership, search, binding resolution, freshness and response budgets in the shared Rust engine. SQLite records remain local and reusable across processes; selection handles belong to the server session that issued them.

Direct callees and live references include the full verified package manifest on the first use of each workspace binding. Later uses carry the exact top-level exports object when its byte span is unambiguous and retain the full manifest when it is ambiguous. The supplied path, byte offsets and lines describe each excerpt, and every excerpt counts toward the response budget.

## Observed Codex baseline

Installed discovery and explicit invocation passed in [#327](https://github.com/mortenbroesby/astrograph/pull/327). An unprompted session used four shell commands and zero Astrograph calls. The [projector replay](https://github.com/mortenbroesby/astrograph/pull/335) verified twelve labeled spans and two imports before and after an edit. It used 672 calls and 1,040,437 serialized result bytes on the original and 643 calls and 1,040,879 bytes on the edit. These are scripted tool calls and result bytes. Neither count measures model turns or tokens.

The [matched frontend trial](../../benchmarks/frontend-lab/grounded-trace-pairs/results.md)
used independently graded pre/post-edit labels and preserved every attempt. The
available arm used shell exclusively. Directed Astrograph used more total
tokens than native shell, and neither arm fully grounded an answer. Cost per
grounded answer is undefined. Use a short pass-capable question to test a
citation-ready treatment at the same required quality before comparing costs.

| Measure | How to report it |
| --- | --- |
| Natural adoption | Unprompted sessions with at least one Astrograph call / all eligible unprompted sessions. Report which tool was selected first. |
| Grounded success and fallback | Passes / all attempts in each arm. Count shell-only, mixed and tool-only sessions separately. Identify when a failed or insufficient Astrograph call preceded shell fallback. |
| Cost and latency | Total observed tokens and seconds across all attempts / number of grounded successes. Report zero successes as undefined, plus per-attempt latency, retries, model turns and tool calls separately. |
| Interface overhead | Measure the model-visible inventory with a named tokenizer and client serialization. On the released 2.0.0 binary, compact JSON for the three entries in `tools/list.result.tools` was 2,645 UTF-8 bytes, excluding the final newline. Client framing and token usage require separate observations. |
| Local execution | Record process startup, first query, warm same-process query, restarted cache reuse and peak memory with the same corpus and output. Keep these timings separate from provider latency. |

## P1 · Diagnose composition and compare interfaces

The [bounded composition diagnostic](../../openspec/changes/trace-frontend-behavior/tasks.md#25-evaluate-bounded-evidence-composition) delivered more bytes for the same two operations. Defer a public tool pending evidence of client savings at matched quality. The [production MCP SDK](https://github.com/mortenbroesby/astrograph/pull/356) shipped with separate wire-compatibility gates.

| Trial | Smallest useful comparison | Decision |
| --- | --- | --- |
| Official Rust MCP SDK | Under [#232](../../engineering/backlog/232.md), pin rmcp, its features, Rust toolchain and protocol revisions. Exercise the three public tools, legacy handshake and each newly claimed revision through a real client. Compare defaults and invalid inputs, cancellation, EOF, stdout purity, coverage, budgets and stale reads. Measure release size, startup, peak RSS, build cost and the protocol code removed or retained. | The production adapter shipped after its separate compatibility and maintenance checks. The earlier Intel compile of rmcp 3.12.0 with 79 locked dependency packages establishes feasibility only. [Official SDK](https://github.com/modelcontextprotocol/rust-sdk) · [Protocol negotiation](https://modelcontextprotocol.io/specification/versioning) |
| One-shot CLI and optional skill | Use the [shipped one-shot commands](../../openspec/specs/direct-cli-retrieval/spec.md) for source search, scoped occurrences and local import resolution. Compare identical paths, spans, unresolved outcomes and serialized evidence across CLI and MCP. Compare shell, CLI and persistent MCP on the same questions. Test an optional agent skill as its own treatment. | Measure whether the shipped commands improve the shell workflow. Keep session handles inside their originating process. Account for process-per-call overhead and the skill’s context cost. |
| Bounded deterministic traversal | Compose existing verified bindings from the same seeds as a targeted series of individual calls. Compare exact use and definition spans on the original and edited trees. Cap depth, work and cumulative serialized bytes. Preserve unresolved and ambiguous edges and distinguish truncation from partial coverage. | Advance to a client trial when the diagnostic preserves exact evidence and reduces delivered bytes within the work ceiling. Saving one outer round trip by batching two supplied seeds establishes batching feasibility. A client trial based on round trips alone needs a reason to expect lower total client cost. Public API shape depends on that trial and a separate decision. |

## P2 · Optimize and widen coverage

Compare schema descriptions and compact output on the same evidence after the adoption baseline. Report client-visible tokens and whole-answer success. Evaluate Claude Code and Copilot with the same discovery, edit and citation checks. Report Windows, macOS and Linux as separate build, execution and distribution results. npm 2.0.0 supports the two Mac architectures.

Keep retrieval execution on the developer’s machine. Remote MCP, hosted agent SDKs, arbitrary code execution and a custom sandbox are outside this design. Bounded native operations cover the composition experiment.
