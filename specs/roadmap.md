# From a local checkout to a cited answer

## The first useful session

A developer opens a TypeScript checkout in Codex CLI or GitHub Copilot CLI and asks, “Where is `algorithmForPurpose` defined, and what does it return for integrity?” The agent finds the declaration, reads the switch arm and answers `sha256` with the checkout-relative file and lines. For the pinned original Astrograph corpus the evidence is [src/hash.ts, lines 27–28](https://github.com/mortenbroesby/astrograph/blob/2da87747f1414bc04daf7c1253197310564877ca/src/hash.ts#L27-L28). In a developer's working tree, an unsaved editor buffer is outside the initial scope. A saved, uncommitted change is inside it.

**Today** the Rust executable reports its version. The [two-question pilot](../benchmarks/README.md) already demonstrates why the citation matters: both clients found the right literal in every trial, but two answers pointed at the wrong lines. The following launch contract and tools are proposals for owner review under #173 and #175.

### What runs on the laptop

1. Build one release executable for the first developer trial with `cargo build --release --locked`. Record its absolute path and revision. A distributed native binary can later occupy that same path without requiring users to build it.
2. For the trial, register the executable with each client separately. The command shapes below are supported by the clients. The proposed Astrograph `serve` entry point still needs implementation. Use an isolated client configuration for acceptance and a checkout-specific server name if registering multiple repositories.

   ```sh
   codex mcp add astrograph-demo -- /absolute/path/astrograph serve --root /absolute/path/checkout
   copilot mcp add astrograph-demo -- /absolute/path/astrograph serve --root /absolute/path/checkout
   ```

3. Each client starts its own child process over stdio. The explicit root binds the session to one worktree. Keep protocol traffic on stdout and diagnostics on stderr. Indexable files and the index stay on the laptop. Source excerpts returned to a client enter that client's model context under its provider settings. The prototype needs no listening port or background service.
4. The agent requests an exact name within that root. Discovery returns bounded candidates, paths and handles. A selected read checks the live bytes against the handle and returns the excerpt with provenance. Two declarations with the same name remain distinguishable. A changed file produces a stale result and a fresh lookup. An incomplete scan identifies the coverage gap. Ending the session discards the in-memory index.

The [architecture](architecture/README.md) owns the boundary between workspace reading, analysis, retrieval, response assembly and transport. The [API spec](api-design/README.md) owns tool behavior. The benchmark driver exercises the same Rust lookup and read logic as the stdio adapter. This lets us ship the prototype's code path and improve its internals as measurements arrive. [Codex MCP configuration](https://developers.openai.com/codex/mcp/) · [Copilot CLI MCP configuration](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers)

## Execution order

| Order and owner issue | Deliverable | Decision or evidence before advancing |
| --- | --- | --- |
| 1. [#173 — agree on the user outcome](https://github.com/mortenbroesby/astrograph/issues/173) | Review this journey, the initial CLI clients, checkout boundary and the drivers below. | Owner accepts scope or records a change. IDE-specific setup, hosted search and general-language support are outside the first release. |
| 2. [#174 — finish the baseline](https://github.com/mortenbroesby/astrograph/issues/174) | Use the tiny fixture for correctness, the pinned historical repo for real navigation and an unrelated licensed repo for held-out evaluation. Build on [PR #176](https://github.com/mortenbroesby/astrograph/pull/176) for the cross-file task. | Independently check labels, replay twice, retain failed native trials, compare paired quality and cost, and document unknown counters under the [benchmark protocol](implementation/benchmarks.md). Review the report before choosing the parser. |
| 3. [#175 — freeze the minimum contract](https://github.com/mortenbroesby/astrograph/issues/175) | Decide the two request/response shapes, source identity, budget units and supported TypeScript syntax using the baseline and fixtures. | Record consequential choices and reversal criteria in the existing ADR log. Explicitly reject or mark unsupported syntax in conformance tests. |
| 4. First Stage 1 PR | Implement the root-bound source reader and exact declaration lookup in Rust. Read and hash the same bytes used for ranges. | A fixture with duplicate names, Unicode, CRLF and same-line declarations yields exact source. Out-of-root paths and symlinks fail closed. |
| 5. Second Stage 1 PR | Connect those functions to `serve` over stdio. Exercise discovery, selected read, edit, retry and process restart through a protocol client. | Old handles cannot return different bytes. A second worktree sees its own edit. Truncation and partial coverage are distinguishable from an empty result. |
| 6. Third Stage 1 PR | Configure fresh Codex and Copilot sessions independently, point both at the same built artifact, and run the opening question plus an edit and a negative case. | Capture client and binary versions, tool calls, exact citations, retries, context cost and elapsed time. Both clients must use the server and produce answers verified against disk. Compare with Stage 0 before expanding scope. |

The engineering harness ([#167](https://github.com/mortenbroesby/astrograph/issues/167), [PR #172](https://github.com/mortenbroesby/astrograph/pull/172)) supplies delivery and verification. Its work can continue independently of product design. Create each implementation contract when its predecessor's evidence is accepted. Keep only the next eligible contract active.

## What determines whether the prototype works

| Driver | Scenario and observable result |
| --- | --- |
| D1 — source correctness and freshness | Look up an exact name, select among duplicates, then edit its definition. Compare cited bytes to disk before and after. An old handle must report staleness. |
| D2 — local scope and isolation | Start two clients in different worktrees, including an ignored file and an escaping symlink. Each process reports only evidence from its allowed files. |
| D3 — coverage and cost | Ask a concept question or follow a cross-file link in later stages. At a fixed serialized budget measure required evidence recovered, omitted evidence, fallback reads and total cost to a correct answer. An unsupported or missing target has an explicit disposition. |
| D4 — practical laptop use | Measure cold first answer, warm lookup, peak memory and time for a saved edit to become visible. Exercise launch paths with spaces and record OS, architecture and client version. Additional OS support requires a fresh installation trial. |
| D5 — client success | Independently score each client's answer and citations on paired questions, including failed and abandoned attempts. Set latency, memory and savings targets after the baseline report. |

## Later milestones

| Stage | Deliverable | Evidence that permits the next decision |
| --- | --- | --- |
| 0. Establish the baseline | Pin two corpora, label questions, implement the local replay and scoring harness, capture native Codex and Copilot runs. | A second run reproduces deterministic scores. Review one successful and one failed answer from prompt through citations and token accounting. |
| 1. Prove source identity | One Rust executable, TypeScript declaration extraction, exact lookup and selective source reads over stdio. | Both clients complete the lookup independently. Duplicate names, Unicode, CRLF, same-line declarations, edits and worktree isolation pass exact-source checks. |
| 2. Find code from intent | Compact signatures, lexical retrieval and a budgeted response assembler. Trial semantic retrieval as a separate variant. | Compare exact, lexical and hybrid variants on held-out concept queries. Keep the least costly variant meeting the quality gate. |
| 3. Explain behavior across files | Follow verified references and imports, group overlapping evidence and report unresolved relationships. | Agents cite every required hop on multi-file tasks within a measured budget. False edges and extra exploration calls appear in the report. |
| 4. Make daily use practical | Profile larger repos, successive edits, warm starts, two simultaneous clients, and installation from a native artifact. | A fresh Codex session and a fresh Copilot session independently launch the same artifact, see a local edit and complete a cited task. Choose persistence, background updates and distribution using these trials. |

The immediate engineering task is stage 0. Parser selection starts after its first report. Add languages one at a time with their own labeled evidence and support boundaries. Revisit a milestone when a design improves retrieval scores but increases the total cost or reduces the correctness of real client answers.
