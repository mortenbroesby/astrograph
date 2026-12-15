# Design questions for Astrograph

[Developer guide](README.md) · [Comparison matrix](capabilities.md) · [Decision worksheet](assessment.md)

Use these questions when reviewing a proposal. Each one identifies a trade-off and a counterexample that could change the evaluation. They leave the choice of interface, implementation and priority open.

| Design question | What could improve? | What could get worse? | Decisive check |
| --- | --- | --- | --- |
| Can a short answer preserve ambiguity? | Fewer irrelevant results to read | A hidden namesake looks unique | In [S2](scenarios.md#s2) give the agent only one visible row. Can it still recognize uncertainty and retrieve the requested alternative? |
| Can reuse preserve freshness? | Lower repeat lookup cost | A valid old selection silently returns an obsolete value | In [S5](scenarios.md#s5) compare the old selection with a fresh request after a same-size edit. Measure recovery separately from refusal. |
| Can broader relationship discovery preserve precision? | More alias and forwarding paths found | Comments, unused imports or unrelated declarations become callers | In [S3](scenarios.md#s3) score every true edge and false attribution separately. One extra correct path cannot excuse a wrong destination. |
| Can fallback preserve the user’s goal? | Unsupported syntax still yields usable source | A successful file read conceals failed structural support | In [N2](scenarios.md#n2) record outline, selected body and exact range independently. Count the reads needed to answer the original question. |
| Can an agent stop earlier without losing proof? | Fewer calls or smaller context | The missing import forces a corrective turn or a guess | In [N4](scenarios.md#n4) hold the task and citation requirement fixed. Compare complete sessions including corrections. |
| Can an aggregate guide a risky decision? | Faster review of a large change | A reassuring summary hides a changed contract or missing baseline | In [R2](scenarios.md#r2) and [R5](scenarios.md#r5) require evidence for the changed value and effective endpoints before accepting the summary. |

## Example review question

Suppose a proposal automatically opens the highest-ranked definition. The proposed benefit is one fewer selection step. Compare it with explicit disambiguation on a unique name, a duplicate name and a renamed import. Record correct answers, wrong targets, requests for clarification and total reads separately. An improvement on unique names leaves the duplicate case open. A different interface can pass if it identifies the same current binding and makes uncertainty visible.

Use the [six planned investigations](README.md) to choose an existing evaluation before adding another. Record a decision only after reviewing the evidence and the strongest contrary case in the [assessment](assessment.md).
