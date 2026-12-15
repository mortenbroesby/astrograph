## Context

Start from the [capability comparison](../../../../comparisons/jcodemunch/capabilities.md),
the [installed comparison for #746](../2026-12-15-consolidate-tree-sitter-analysis/comparison.md#current-source-qualification-for-746)
and [Parcel refresh](../../../../benchmarks/comparators/parcel-refresh.md).
Those observations concern jCodeMunch 1.108.501. Use its
[public specification](https://github.com/jgravelle/jcodemunch-mcp/blob/b7fba3774bfae290f34534c1df118239262c84a6/SPEC.md)
for historical replay. Before new trials freeze a published release,
matching documentation and actual installed version. If a newer release is
available, run that separately before making a present-day claim. Record
Astrograph's installed version, commit and binary digest in every series.

## Goals / Non-Goals

**Goals.** Close verified gaps and identify defensible leads in specific
developer actions. Preserve source ownership, freshness and isolation.
Give a second reader enough evidence to disprove each recommendation.

**Non-goals.** Reconstructing private algorithms, matching tool names,
counting grammars as quality, declaring an overall winner or inferring agent
adoption, billing or productivity from directed calls.

## Decisions

### Study from outside

Follow the [clean-room boundary](../../../../.agents/instructions/clean-room.md)
and [completion rules](../../../../specs/implementation/benchmarks.md#when-is-a-behavior-verified).
Resume from the existing record. Before observing, freeze the question,
prediction, falsifier, permitted public operations, checkout, edits, exact
answers and valid alternatives, exclusions and budget. Use original or
permitted inputs. Keep raw transcripts private. Pass only independently
written behavior, public references and unresolved questions to implementers.
Never inspect the comparator installation, implementation or index.

### Compare one complete action

Use the same pinned fixture tree, environment class and question. Allow
different public routes. Capture actual tool offers, effective configuration,
startup, preparation, calls, complete serialized replies, waits, retries and
errors through the first correct current answer or budget exhaustion.
Separate CLI, MCP startup and steady state. Count schema and payload bytes
separately. Record token counts only with a pinned tokenizer. Missing internal
counters and provider costs stay unknown.

Before viewing results set numeric call, reply-byte and time limits per
action, the primary measure, minimum meaningful improvement, regression
ceilings and repetition method. Use at least two fresh runs per condition
for deterministic checks. For timing claims alternate order, report samples
and variability and require the predeclared margin beyond observed noise.
Keep baseline and candidate separate. Give neither tool the answer during
discovery. Grade against fixture bytes and independently reviewed labels.

### Decide per action

| Verdict | Evidence required |
| --- | --- |
| Behind | The comparator completes the action and Astrograph fails it or breaches an agreed limit. |
| Parity | Both deliver the required evidence within limits and all mandatory controls pass. |
| Ahead | Astrograph passes and the comparator demonstrably fails the same supported action, or both pass and Astrograph beats the agreed margin without a protected regression. Confirm on an unseen fixture. |
| Neither completes | Both fail. Keep the developer gap open. |
| Unresolved | Missing proof, incompatible capabilities, conflicting runs or an invalid grader prevent a comparison. Name the next discriminating check. |

Record unsafe answers separately from safe refusals. A refusal can pass a
negative control but cannot complete a requested positive retrieval.
Report a missing public operation as a coverage difference. Try equivalent
permitted routes within the frozen budget before assigning a verdict.
Require all protected controls for both correctness and efficiency leads.
Never convert
an untested or unsupported path into a measured win. A faster wrong answer
earns no efficiency credit.

### Record the decision

Use one row per action in the existing comparison evidence. Include the
version pair, checkout and fixture revision, prediction, evidence link,
delivered facts, first correct step and total cost, controls, reviewer,
verdict and what would reverse it. Give an unresolved action an owner and
a concrete next check. A gap requires an original failing example and a
bounded proposed correction. Test the smallest correction against the
unchanged baseline and comparator before adopting it. Revert or defer it
if it loses required evidence or exceeds a protected ceiling.

### Work in order

1. **Indexing and invalidation.** Can a developer reopen the current method
   after an edit without a rebuild? Predict a same-size timestamp-preserving
   edit behaves like a normal edit. Old bytes refute it. Extend Parcel with
   an unchanged linked checkout, move, deletion and malformed input. Separate
   a delayed ordinary read, restart alone and restart after indexing. Preserve the historical failure.
2. **Symbol identity and relocation.** After moving a method and putting a
   same-name decoy at its old span, can the developer find its new owner?
   Predict a stale selection is rejected or safely revalidated and fresh
   discovery recovers the moved declaration. A silent rebind disproves safety.
   Check rename, deletion, ambiguous copies, UTF-8 and CRLF spans independently.
3. **Search ranking and ambiguity.** Can a developer locate the active
   implementation with a short query? Reuse [matched lookup](../../../../benchmarks/jcodemunch-matched/implementation-lookup.md).
   Predict the correct declaration and excerpt survive same-name distractors.
   Grade top one, three and five separately. A right file with a missing
   declaration fails. Require explicit ambiguity where no unique answer exists.
4. **Context selection and response budgets.** Can the developer cite the
   declaration and supporting lines within a tight limit? Predict compact
   discovery plus a selected read saves bytes. Compare direct excerpts too.
   Count the extra call, omissions and complete replies at the boundary and
   just below it. A cheaper incomplete answer refutes the prediction.
5. **Relationship discovery and verification.** Which caller reaches the
   active destination after a retarget? Predict the old edge disappears and
   the new call site and destination are both cited. Reuse the
   [caller controls](../../qualify-direct-caller-parity/proposal.md), a decoy
   property and an unresolved edge. Coordinate with [#773](https://github.com/mortenbroesby/astrograph/pull/773)
   for Frontend Lab callback and workspace labels. That work owns indexed
   relationship implementation. Keep textual candidates, verified links
   and separately prepared C# compiler evidence distinct.
6. **Language registration and extensibility.** Can a contributor add one
   declaration form without changing unrelated operations? Predict a bounded
   Astrograph change preserves the [operation matrix](../../../../docs/declaration-support.md).
   Use a disposable test-only case and check eligibility, owner, outline,
   unsupported routes, grammar provenance and rollback. Compare public
   outcomes for shared languages. Compare extension effort only if both
   expose equivalent permitted contributor workflows. Otherwise report
   Astrograph effort alone and leave relative effort unknown.

## Risks / Trade-offs

A fixture can teach a ranking rule or a grader can reward a convincing decoy.
Reserve unseen cases and challenge the grader before trusting scores. A
comparator release can change defaults mid-study. Freeze the series and
restart affected comparisons under a new pin. Reuse existing receipts only
where their inputs and criteria match. Record each step as done or blocked,
with evidence and a resume condition, before proceeding in order.
