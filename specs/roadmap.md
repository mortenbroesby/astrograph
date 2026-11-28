# From a local checkout to a cited answer

## Product goal

Astrograph is a local, deterministic code context engine. An agent entering an unfamiliar checkout should be able to see what has been indexed, find an implementation from a name or a description, follow its relationships, and retrieve enough exact source to answer a question within a caller-supplied budget. The original product exposed these capabilities through progressive discovery and ranked context assembly. The Rust lexical pilot tests the first part of that journey. [Original Astrograph README](https://github.com/mortenbroesby/astrograph/blob/0e0a308f/README.md)

Use the picker-to-draft journey to decide when the broader workflow is ready. Starting without a filename, the agent must locate the picker, distinguish its selection handler from a same-name distractor, and follow the change into the draft. Its answer must cite the decision and the update. Repeat after editing the update site. Score the full interaction, including any source the agent had to fetch after the initial bundle. The [navigation contract](api-design/README.md#navigating-from-a-question-to-source) defines the evidence at each step.

## The first useful session

A developer opens a frontend monorepo in Codex CLI or Copilot CLI and asks, “Can we simplify how Nemlig handles product selection? Find what belongs in shared code and what needs to stay Nemlig-specific.” The first trial uses the [public Everyday Assistants checkout](https://github.com/mortenbroesby/everyday-assistants/tree/0780dc2d357f7c09751db156f3fdbbc922b42edb). The agent should discover app and shared implementations automatically, identify callers and existing ownership, and cite evidence for a bounded recommendation. A defensible recommendation to keep behavior local counts. Score evidence and reasoning independently of which refactor is proposed. The second journey traces an alternative-product choice from picker to draft. The private workplace blocker example illustrated that question style and is outside the corpus.

**Owner-selected priority.** Score correctness and citation support against the frozen task rubric first. Only compare efficiency among answers that pass both gates. Among passing answers, prioritize fewer total tokens, with elapsed time a close second. Start with the two CLIs. Verify any Copilot app integration separately. Frontend TypeScript/React is first; .NET support follows its own corpus and tests.

**First experiment.** Record one native session per CLI, then build a small local lexical retrieval prototype and repeat the same question. Use the same checkout, client, instructions and tools apart from Astrograph. Record whether the agent actually chose Astrograph. Keep misses, fallbacks, cached token counters and startup time. One paired observation per client can steer the next experiment; broader repeated and held-out tasks are required for savings claims. Exact-source fixtures remain correctness gates.

### What runs on the laptop

1. Build one release executable for the first developer trial with `cargo build --release --locked`. Record its absolute path and revision. A distributed native binary can later occupy that same path without requiring users to build it.
2. Aim for one executable per laptop and opt-in per repository, using machine-local configuration. Linked worktrees inherit the repository choice but each process reads only its selected worktree. For the trial, register the executable with each client separately. The command shapes below are supported by the clients. The proposed Astrograph `serve` entry point still needs implementation. Use an isolated client configuration for acceptance and a checkout-specific server name if registering multiple repositories.

   ```sh
   codex mcp add astrograph-demo -- /absolute/path/astrograph serve --root /absolute/path/checkout
   copilot mcp add astrograph-demo -- /absolute/path/astrograph serve --root /absolute/path/checkout
   ```

3. Each client starts its own child process over stdio. The explicit root binds the session to one worktree. Keep protocol traffic on stdout and diagnostics on stderr. Indexable files and the index stay on the laptop. Source excerpts returned to a client enter that client's model context under its provider settings. The prototype needs no listening port or background service.
4. The prototype accepts an ordinary text query or an identifier within that root. Discovery returns bounded candidates, paths and handles. A selected read checks the live bytes against the handle and returns the excerpt with provenance. Two declarations with the same name remain distinguishable. A changed file produces a stale result and a fresh lookup. An incomplete scan identifies the coverage gap. Ending the session discards the in-memory index. Add persistent caching only if warm reuse measurably improves the journey and worktree/edit isolation remains correct.

The [architecture](architecture/README.md) owns the boundary between workspace reading, analysis, retrieval, response assembly and transport. The [API spec](api-design/README.md) owns tool behavior. The benchmark driver exercises the same Rust lookup and read logic as the stdio adapter. This lets us ship the prototype's code path and improve its internals as measurements arrive. [Codex MCP configuration](https://developers.openai.com/codex/mcp/) · [Copilot CLI MCP configuration](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers)

## Execution order

| Order and owner issue | Deliverable | Decision or evidence before advancing |
| --- | --- | --- |
| 1. [#173 — product direction](https://github.com/mortenbroesby/astrograph/issues/173) | Use Nemlig refactor discovery and the priorities above as the first product journey. | An independent reader can identify shared and app-specific responsibilities and verify the cited code against the pinned checkout. |
| 2. [#174 — baseline pilot](https://github.com/mortenbroesby/astrograph/issues/174) | Run both native CLIs before introducing the tool. Retain the existing [historical cross-file study](https://github.com/mortenbroesby/astrograph/pull/176) as a separate corpus. | Freeze prompt, labels, source revision and per-client outcomes, including unavailable counters. |
| 3. [#175 — working prototype](https://github.com/mortenbroesby/astrograph/issues/175) | Connect bounded lexical source discovery to a local stdio server and repeat the ordinary question through both clients. | Show tool adoption, pinpoint citations, observed token counts and elapsed time alongside each baseline. Investigate failures before broadening scope. |
| 4. Harden the useful path | Evaluate exact declaration lookup, duplicate names, saved edits, stale handles, symlink boundaries, worktrees and serialized response limits. Select parser and caching designs using measured needs. | Exact-source fixtures and fresh-client trials pass on the same artifact. |
| 5. Expand evaluation | Add the picker-to-draft behavior trace, an unrelated held-out repository, repetitions, and later a .NET task set. | Compare quality and total cost at matched success across realistic questions before publishing performance claims. |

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
| 2. Find code from intent | Compact signatures, lexical retrieval and a budgeted response assembler. Trial semantic retrieval as a separate variant. | Compare exact, lexical and hybrid variants on held-out concept queries. Keep the least costly variant meeting the quality gate. |
| 3. Explain behavior across files | Follow verified references and imports, group overlapping evidence and report unresolved relationships. | Agents cite every required hop on multi-file tasks within a measured budget. False edges and extra exploration calls appear in the report. |
| 4. Make daily use practical | Profile larger repos, successive edits, warm starts, two simultaneous clients, and installation from a native artifact. | A fresh Codex session and a fresh Copilot session independently launch the same artifact, see a local edit and complete a cited task. Choose persistence, background updates and distribution using these trials. |

Add languages one at a time with their own labeled evidence and support boundaries. Revisit a milestone when a design improves retrieval scores but increases the total cost or reduces the correctness of real client answers.
