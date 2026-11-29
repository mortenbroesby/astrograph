# From a local checkout to a cited answer

## Product goal

Astrograph is a local, deterministic code context engine. An agent entering an unfamiliar checkout should be able to see what has been indexed, find an implementation from a name or a description, follow its relationships, and retrieve enough exact source to answer a question within a caller-supplied budget. The original product exposed these capabilities through progressive discovery and ranked context assembly. The Rust lexical pilot tests the first part of that journey. [Original Astrograph README](https://github.com/mortenbroesby/astrograph/blob/0e0a308f/README.md)

Use the picker-to-draft journey to decide when the broader workflow is ready. Starting without a filename, the agent must locate the picker, distinguish its selection handler from a same-name distractor, and follow the change into the draft. Its answer must cite the decision and the update. Repeat after editing the update site. Score the full interaction, including any source the agent had to fetch after the initial bundle. The [navigation contract](api-design/README.md#navigating-from-a-question-to-source) defines the evidence at each step.

**Scope and non-goals.** The first release serves a developer using Codex CLI to investigate one local frontend checkout. Astrograph supplies source evidence; the developer and agent decide whether to refactor. Hosting repositories, editing code on the user's behalf and providing organization-wide search are outside this release. The pilot supports lexical discovery. Exact declaration reads, graph navigation, additional languages and other client installations each require their own acceptance evidence.

## The first useful session

A developer opens a frontend monorepo in Codex CLI and asks, “Can we simplify how Nemlig handles product selection? Find what belongs in shared code and what needs to stay Nemlig-specific.” The first trial uses the [public Everyday Assistants checkout](https://github.com/mortenbroesby/everyday-assistants/tree/0780dc2d357f7c09751db156f3fdbbc922b42edb). The agent should discover app and shared implementations automatically, identify callers and existing ownership, and cite evidence for a bounded recommendation. A defensible recommendation to keep behavior local counts. Score evidence and reasoning independently of which refactor is proposed. The second journey traces an alternative-product choice from picker to draft. The private workplace blocker example illustrated that question style and is outside the corpus.

**Owner-selected priority.** Score correctness and citation support against the frozen task rubric first. Only compare efficiency among answers that pass both gates. Among passing answers, prioritize fewer total tokens, with elapsed time a close second. Use Codex CLI for the baseline, prototype and graph-navigation acceptance trials. Once Codex completes the cited picker-to-draft journey after an edit, revisit Copilot CLI as a portability trial. Frontend TypeScript/React is first; .NET support follows its own corpus and tests.

**First experiment and next step.** The completed Nemlig trial compared native tools with the Rust server available in both CLIs. Copilot called Astrograph once and both answers passed. Codex made zero calls and both answers missed the quality gate. In a fresh diagnostic Codex session, verify that the client can list and call `search_code`. Then test automatic discovery on held-out refactor questions before advancing graph navigation. Keep diagnostics distinct from unprompted adoption trials. [Pinned trial, rubric and results](../benchmarks/nemlig-refactor/README.md)

### What runs on the laptop

1. Build one release executable for the first developer trial with `cargo build --release --locked`. Record its absolute path and revision. A distributed native binary can later occupy that same path without requiring users to build it.
2. Aim for one executable per laptop and opt-in per repository, using machine-local configuration. Linked worktrees inherit the repository choice but each process reads only its selected worktree. For the trial, register the executable in Codex CLI. The existing `serve --root` entry point exposes lexical search. Use an isolated client configuration for acceptance and a checkout-specific server name if registering multiple repositories.

   ```sh
   codex mcp add astrograph-demo -- /absolute/path/astrograph serve --root /absolute/path/checkout
   ```

3. Each client starts its own child process over stdio. The explicit root binds the session to one worktree. Keep protocol traffic on stdout and diagnostics on stderr. Indexable files and the index stay on the laptop. Source excerpts returned to a client enter that client's model context under its provider settings. The prototype needs no listening port or background service.
4. Today the prototype ranks bounded excerpts and returns relative paths and line numbers. The planned navigation contract adds source handles. A selected read checks the live bytes against the handle and returns the excerpt with provenance. Two declarations with the same name remain distinguishable. A changed file produces a stale result and a fresh lookup. An incomplete scan identifies the coverage gap. Ending the session discards the in-memory index. Add persistent caching only if warm reuse measurably improves the journey and worktree/edit isolation remains correct.

The [architecture](architecture/README.md) owns the boundary between workspace reading, analysis, retrieval, response assembly and transport. The [API spec](api-design/README.md) owns tool behavior. The benchmark driver exercises the same Rust lookup and read logic as the stdio adapter. This lets us ship the prototype's code path and improve its internals as measurements arrive. [Codex MCP configuration](https://developers.openai.com/codex/mcp/)

## Execution order

| Order and owner issue | Deliverable | Decision or evidence before advancing |
| --- | --- | --- |
| 1. [#173 — product direction](https://github.com/mortenbroesby/astrograph/issues/173) | Use Nemlig refactor discovery and the priorities above as the first product journey. | An independent reader can identify shared and app-specific responsibilities and verify the cited code against the pinned checkout. |
| 2. [#174 — baseline pilot](https://github.com/mortenbroesby/astrograph/issues/174) | Run Codex CLI with its native tools before introducing the tool. Retain the existing [historical cross-file study](https://github.com/mortenbroesby/astrograph/pull/176) as a separate corpus. | Freeze prompt, labels, source revision and Codex outcomes, including unavailable counters. |
| 3. [#175 — working prototype](https://github.com/mortenbroesby/astrograph/issues/175) | Connect bounded lexical source discovery to a local stdio server and repeat the ordinary question in a fresh Codex session. | Show tool adoption, pinpoint citations, observed token counts and elapsed time alongside the native Codex baseline. Investigate failures before broadening scope. |
| 4. Harden the useful path | Evaluate exact declaration lookup, duplicate names, saved edits, stale handles, symlink boundaries, worktrees and serialized response limits. Select parser and caching designs using measured needs. | Exact-source fixtures and fresh Codex trials pass on the same artifact. |
| 5. Expand evaluation | Add the picker-to-draft behavior trace, an unrelated held-out repository, repetitions, and later a .NET task set. | Compare quality and total cost at matched success across realistic questions before publishing performance claims. |

The engineering harness ([#167](https://github.com/mortenbroesby/astrograph/issues/167), [PR #172](https://github.com/mortenbroesby/astrograph/pull/172)) supplies delivery and verification. Its work can continue independently of product design. Create each implementation contract when its predecessor's evidence is accepted. Keep only the next eligible contract active.

## What determines whether the prototype works

Journey IDs below identify reproducible questions. D1–D5 identify the qualities needed to answer them. The milestone numbers refer to the [execution order](#execution-order).

| Journey and driver | Stimulus and required response | Measurement and milestone |
| --- | --- | --- |
| J1 Exact definition and J2 saved edit · D1 source correctness and freshness | Select the second of two same-name declarations. Make a same-length edit, read the old handle, then repeat discovery. The selected path and byte range identify the intended definition; the old selection reports stale and fresh discovery cites the edited source. | At milestone 4 compare bytes and half-open endpoints against the fixture. Count incorrect selections, stale reads accepted and old records surviving refresh. The [selected-source scenario](../benchmarks/selected_source.py) validates these observations; the real-adapter trial belongs to #175. |
| J3 Worktree isolation · D2 local scope | Start two client sessions on linked worktrees with different edits at the same relative path. Include an ignored file and a symlink into the other checkout. Only eligible source from the selected root may appear. | At milestones 3–4 check returned paths and bytes; any outside-root disclosure fails. Review what crosses the stdio boundary and which excerpts enter provider context. [Architecture boundary](architecture/README.md#from-checkout-to-answer) · [Worktree checks](../rust/tests/worktrees.py) |
| J4 Concept discovery and J5 cross-file explanation · D3 coverage and cost | Starting without a filename, locate the picker; then follow its selection to the draft update. At a tight budget preserve verifiable evidence and identify omissions. | At milestone 3 score the initial refactor answer. At milestone 5 count required hops recovered, false links, omitted evidence, fallback reads and total tokens to the grounded answer. Include metadata and escaping in serialized byte counts. [Navigation contract](api-design/README.md#navigating-from-a-question-to-source) · [Benchmark scoring](implementation/benchmarks.md#score-and-decide) |
| J6 Negative and partial results · D3 coverage and cost | Search first for an absent name in a readable checkout, then repeat with an unreadable eligible file. Report the difference and retain any verified hits. | At milestone 3 check complete-empty and partial-empty dispositions and the mixed-file case; falsely complete coverage fails. For milestone 5 record unresolved cross-file targets separately from confirmed relationships. [Coverage contract](../openspec/specs/search-source-coverage/spec.md) |
| J2 Saved edit and J3 Worktree launch · D4 practical laptop use | Launch the pinned artifact from a path containing spaces, issue the first query, repeat it warm and edit a source. Record when fresh evidence becomes visible. | At milestone 4 record launch outcome, cold and warm elapsed time, edit-to-visible time and peak resident memory with corpus, OS, CPU architecture and client version. Repeat on each claimed platform. [Comparison protocol](implementation/benchmarks.md#compare-equivalent-work) |
| J4 Refactor discovery and J5 picker-to-draft · D5 client success | Ask the ordinary question in fresh Codex sessions with native tools and with Astrograph available. Score the recommendation and citations independently; retain zero tool calls, failures and abandoned attempts. | At milestones 2–3 compare pass counts and adoption. At milestone 5 repeat after an edit and on a held-out repository. Among passing answers compare total tokens first and elapsed time second. [Nemlig trial and rubric](../benchmarks/nemlig-refactor/README.md) |

**Decision boundary.** Exact bytes, isolation, truthful coverage and an explicit caller budget are correctness requirements. The baseline in #174 supplies the evidence for latency, memory and token-saving targets. Keep unknown counters visible. A fast answer with an unsupported citation fails the quality gate. The owner has prioritized Codex CLI and frontend TypeScript/React; a passing post-edit journey triggers reconsideration of Copilot portability. If more evidence improves recall but increases total answer cost, bring both measurements to the owner before freezing retrieval or storage decisions in #175.

## Later milestones

| Stage | Deliverable | Evidence that permits the next decision |
| --- | --- | --- |
| 2. Find code from intent | Compact signatures, lexical retrieval and a budgeted response assembler. Trial semantic retrieval as a separate variant. | Compare exact, lexical and hybrid variants on held-out concept queries. Keep the least costly variant meeting the quality gate. |
| 3. Explain behavior across files | Follow verified references and imports, group overlapping evidence and report unresolved relationships. | Agents cite every required hop on multi-file tasks within a measured budget. False edges and extra exploration calls appear in the report. |
| 4. Make daily use practical | Profile larger repos, successive edits, warm starts, two simultaneous sessions, and installation from a native artifact. | A fresh Codex session launches the artifact, sees a local edit and completes a cited task. Choose persistence, background updates and distribution using these trials. |

Add languages one at a time with their own labeled evidence and support boundaries. Revisit a milestone when a design improves retrieval scores but increases the total cost or reduces the correctness of real client answers.
