# When results disagree

[Developer guide](README.md) · [Interpretation rules](behavior.md) · [Reproduction cases](scenarios.md)

Start with the apparent contradiction. The last column describes the smallest useful follow-up and the claim to withhold if it fails. These are case-specific observations from the pinned study.

| What the reader sees | What both results allow | What would settle it? |
| --- | --- | --- |
| [S1](scenarios.md#s1) · No hits for a name known to exist | The search covered a smaller population than the checkout. | Confirm inclusion of the exact file and its declaration. Limit any absence claim to the inspected population. |
| [S2](scenarios.md#s2) · One result for a name with two definitions | A display limit can hide ambiguity. | Remove the cap and inspect both paths. Withhold a unique identification until the binding or requested scope selects one. |
| [S3](scenarios.md#s3) · Three consuming files and one direct caller reported | An import can go unused. The caller view can also miss real aliased or forwarded calls. | Inspect the invocation in each consumer and resolve every alias. Preserve the forwarding module as a separate step. |
| [R1](scenarios.md#r1) · Empty impact preview, deletion warning and a useful rename plan | Different questions expose different evidence about the same consumer. | Read the import and call together. A verified consumer blocks an unsupported deletion even if a preview is empty. Verify the proposed rename separately. |
| [S5](scenarios.md#s5) · Lookup succeeds with yesterday’s value | A valid selection can point to stale material. | Compare the current line with retained and newly discovered selections. Record which recovery action changed each answer. |
| [N2](scenarios.md#n2) · Outline succeeds and body expansion fails | Identifying a declaration and extracting its span are separate capabilities. | Read the surrounding lines. Credit recovery of the body while keeping the failed expansion visible. |
| [N3](scenarios.md#n3) · Deadline expired and the project later appears | The client stopped waiting before it knew the outcome. | Reconnect and verify the inventory and selected files before retrying. Spot checks leave full completion uncertain. |
| [N4](scenarios.md#n4) · Relevant context but insufficient evidence to justify an answer | Source can be correct while the import connecting it to the task is missing. | Require citations for caller, binding and implementation. Count extra reads in any later efficiency claim. |
| [R2](scenarios.md#r2) · Complete migration count and changed price | A corresponding declaration exists but its result changed. | Compare outputs at both endpoints. Keep presence and behavior as separate conclusions. |
| [R4](scenarios.md#r4) · Four unused candidates in one report and none in another | Missing importers and conservative classification have different evidence thresholds. | Inspect entry points and missing signals. Neither list establishes safe removal. |
| [R5](scenarios.md#r5) · Known edit and empty revision report | Both effective endpoints were identical. | Verify the actual revision pair and repeat on distinct endpoints. Discard conclusions about the intended interval until then. |

## If the reports still disagree

Record the question, selected root and revision, the smallest confirmed fact, the competing result and the unresolved link. A useful answer can say that the consumer imports the target while its invocation remains unverified. Keep the specific limitation attached when that answer feeds a later impact or refactoring decision.

The [assessment](assessment.md) tracks Astrograph outcomes separately. Do not transfer a failure to another product or later version without reproducing it there.
