## Context

The [current comparison](../../../comparisons/jcodemunch/assessment.md) and [language observations](../../../comparisons/jcodemunch/languages.md) give starting points. All examples below are original proposals. The [first two baselines](../../../comparisons/jcodemunch/assessment.md#reopening-definitions-and-callers) cover the starting failures. Candidate comparisons remain open.

## Goals / Non-Goals

An agent should be able to say “This is the function, here is the branch that matters, and this is why I believe this caller reaches it.” When the last step is uncertain, show the candidate and the missing fact. Judge answers against the source. Leave timing, token comparisons, scoring, aggregate parity and extraction speed for later.

## Decisions

1. **Start at the broken handoff.** If the definition already has a verified range, inspect budget selection and public serialization before editing extraction. If lookup sees a binding that the outline drops, inspect projection first. Use the existing registered walker for a demonstrated extraction gap. Reconsider ast-grep only with a specific missing structural query and a simpler reproducible result. A syntactic match alone cannot establish dispatch.
2. **Share evidence handling.** Keep checkout, path, source revision, range, owner, evidence strength, coverage and follow-up validation independent of syntax. Reuse existing selections where possible. Require a second language test for a shared change. If only one language needs a rule, explain which syntax or binding fact forces it and run an unaffected language control.
3. **Isolate language facts.** JS receiver rebinding, JSX tags, TS configuration and CommonJS assignment belong to their language rules. Rust inherent methods exercise owner identity without requiring trait dispatch or inline modules. Probe C file eligibility first. Use C for exact text and local linkage counterexamples. When excluded, require an honest coverage boundary and a permitted next action. Never bypass ignore, checkout or source policy.
4. **Separate evidence from presentation.** Validate file bytes and binding first, then inspect the first human-readable response as well as structured results. A continuation counts only after an agent can execute it with the information returned.

## Small comparison for every material change

Before each independently shippable behavior change, select one positive and one misleading variation from its story. If a story splits, repeat for each changed behavior. Write down the expected answer and forbidden inference from the source before opening either tool.

1. Save the original example and variation with paths, line numbers and revision. Give Astrograph before and after the change and a pinned jCodeMunch release the same files and question. Use their ordinary public workflows. Follow the offered next step. Reuse an existing observation only for identical inputs, version and question.
2. Use the [observer boundary](../../../.agents/instructions/clean-room.md). A separate observer supplies sanitized observations to the implementer. Keep private captures local. Compare answers on the example code, never product internals.
3. Record the following short note in the delivery PR. Link any new durable finding from the [comparison library](../../../comparisons/README.md). If a tool lacks the operation, distinguish unsupported from an empty answer. Record an unavailable run as pending. Do not infer parity.

| Review question | Evidence to fill in |
| --- | --- |
| What did the agent ask? | Tiny code example, variant, exact question and allowed scope |
| What proves the answer? | File, lines, relevant binding or bytes, and counterexample |
| What changed? | Astrograph base and candidate revisions, public actions, citations and next step before and after |
| What did jCodeMunch show? | Version, public actions, supported answer and any misleading lead |
| Would we ship this? | Keep, revise or defer, why, and the remaining uncertainty |

**Worked expectation for story 4.** In `class Meter { tick(){ this.flush() } flush(){} }` beside `class Log { flush(){} }`, the source names a call through the current receiver. Show the Meter member as a scoped candidate unless dispatch is proven. A list containing both names cannot establish that Log runs. Change the receiver to a parameter and check that certainty drops. If either product asserts a unique runtime target without justification, reject that claim even when both agree.

## Risks / Trade-offs

A larger outline can bury its useful entries. Preserve source order and explicit continuation. More text matches can mislead callers. Keep lexical evidence distinct and scoped. A larger response may hide a broken handoff. Force omission in tests with existing bounds and inspect what survives. If a second language demands a new resolver, keep that extension separate and exercise the shared boundary with existing supported operations.

## Delivery order

Start with story 1, then 2. Story 3 can reuse 1 independently. Use 2 and 3 for 4, then 4 and 5 for 6. Story 7 can proceed after 1. Finish 8 with the verified edges from 4 and 5. Reconcile [structural traversal](../build-structural-call-traversal/tasks.md), [import steps](../verify-local-import-step/tasks.md) and [JSX citation](../cite-jsx-component-use/tasks.md) before assigning work. A JSX range citation alone does not establish a reference. Respect existing deferrals and owner decisions.
