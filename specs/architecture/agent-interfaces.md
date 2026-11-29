# Local interfaces for coding agents

Astrograph retrieves and verifies evidence from one local checkout. MCP over stdio is the primary client boundary. The current CLI starts the server and reports its version. Keep workspace membership, search, binding resolution, freshness and response budgets in the Rust engine. A future one-shot CLI would call those same operations. SQLite records remain local and reusable across processes; selection handles belong to the server session that issued them.

## P0 · Measure the ordinary Codex journey

Installed discovery and explicit invocation passed in [#327](https://github.com/mortenbroesby/astrograph/pull/327). An unprompted session used four shell commands and zero Astrograph calls. The [projector replay](https://github.com/mortenbroesby/astrograph/pull/335) verified twelve labeled spans and two imports before and after an edit. It used 672 calls and 1,040,437 serialized result bytes on the original and 643 calls and 1,040,879 bytes on the edit. These are scripted tool calls and result bytes. Neither count measures model turns or tokens.

Use the existing `grounded-trace-pairs` contract after `calibrate-citation-grading`. Freeze model, client version, tool inventory, prompt, worktree revision, budgets and labels. Counterbalance fresh sessions with shell alone, Astrograph available without a hint, and explicitly directed Astrograph. Preserve timeouts, zero-use sessions, wrong citations and missing counters. Use the existing adjudication rules for original and edited trees. [Benchmark protocol](../implementation/benchmarks.md) · [Independent labels](../../openspec/changes/trace-frontend-behavior/projector-trace-labels.md)

| Measure | How to report it |
| --- | --- |
| Natural adoption | Unprompted sessions with at least one Astrograph call / all eligible unprompted sessions. Report which tool was selected first. |
| Grounded success and fallback | Passes / all attempts in each arm. Count shell-only, mixed and tool-only sessions separately. Identify when a failed or insufficient Astrograph call preceded shell fallback. |
| Cost and latency | Total observed tokens and seconds across all attempts / number of grounded successes. Report zero successes as undefined, plus per-attempt latency, retries, model turns and tool calls separately. |
| Interface overhead | Measure the model-visible inventory with a named tokenizer and client serialization. On the released 2.0.0 binary, compact JSON for the three entries in `tools/list.result.tools` was 2,645 UTF-8 bytes, excluding the final newline. Client framing and token usage require separate observations. |
| Local execution | Record process startup, first query, warm same-process query, restarted cache reuse and peak memory with the same corpus and output. Keep these timings separate from provider latency. |

## P1 · Compare changes against that baseline

| Trial | Smallest useful comparison | Decision |
| --- | --- | --- |
| Official Rust MCP SDK | Under [#232](../../engineering/backlog/232.md), pin rmcp, its features, Rust toolchain and protocol revisions. Exercise the three public tools, legacy handshake and each newly claimed revision through a real client. Compare defaults and invalid inputs, cancellation, EOF, stdout purity, coverage, budgets and stale reads. Measure release size, startup, peak RSS, build cost and the protocol code removed or retained. | Replace the adapter only after conformance and measured maintenance benefit justify the runtime and dependency cost. The earlier Intel compile of rmcp 3.12.0 with 79 locked dependency packages establishes feasibility only. [Official SDK](https://github.com/modelcontextprotocol/rust-sdk) · [Protocol negotiation](https://modelcontextprotocol.io/specification/versioning) |
| One-shot CLI and optional skill | Prototype `astrograph search QUERY`, `astrograph occurrences PATH QUERY` and `astrograph follow-import PATH SYMBOL` using the existing engine. Define checkout selection, stdout JSON, stderr, exit codes and budget handling. Compare identical paths, spans, unresolved outcomes and serialized evidence across CLI and MCP. Compare shell, CLI and persistent MCP on the same questions. Test an optional agent skill as its own treatment. | Add commands when they preserve the contract and improve a measured shell workflow. Keep session handles inside their originating process. Account for process-per-call overhead and the skill’s context cost. |
| Bounded deterministic traversal | Prototype one supported local binding chain with exact use and definition spans. Compare a composed request with individual calls against the same original and edited labels. Cap depth, work, and cumulative serialized bytes; detect cycles. Return unresolved or ambiguous edges with their source site and distinguish truncation from partial coverage. | Expand only if grounded correctness holds and cumulative calls, bytes or end-to-end cost improve. A proposed `trace_symbol` is an experiment; inferred runtime targets need independent evidence. |

## P2 · Optimize and widen coverage

Compare schema descriptions and compact output on the same evidence after the adoption baseline. Report client-visible tokens and whole-answer success. Evaluate Claude Code and Copilot with the same discovery, edit and citation checks. Report Windows, macOS and Linux as separate build, execution and distribution results. npm 2.0.0 supports the two Mac architectures.

Keep retrieval execution on the developer’s machine. Remote MCP, hosted agent SDKs, arbitrary code execution and a custom sandbox are outside this design. Bounded native operations cover the composition experiment.
