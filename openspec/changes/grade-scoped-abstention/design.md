## Context

The matched Zustand study already binds a blinded answer ID to the SHA-256 of the actual response and checks its semantic judgments against authenticated citations. Its fixed roster, hook-specific facts and full-corpus exposure describe a different task. Preserve those records and reuse the ID/digest convention, existing verified Zustand export and Git object/source-range checks where applicable.

## Decisions

Use one independently authored question from the pinned public Zustand revision. Freeze the identical question, labeled claims and legitimate citation alternatives, Git identities and both allowlists in registration before implementing the scorer. A full view establishes every requested fact. A restricted view still establishes part of the answer and withholds evidence needed for at least one other fact. The scope of abstention is what the supplied view establishes. These fixtures support no claim about the absence of behavior in the full repository.

Build only the two authorized views from verified bytes. A path or range available to the grader but outside the response's assigned view cannot support an answer. Keep source-only blind review inputs free of condition identifiers, oracle answers, provider usage and timing. Rejoin external semantic judgments by opaque ID and digest, use the independent oracle for the assigned view, and check actual citation path, coordinates and bytes. Explicitly grade supported content, unsupported assertions, correct scoped abstention and source support. Extra material claims require assessment. A response that refuses everything misses any supported facts.

Version the records and freeze the roster. Separate the count and denominator for fully grounded answers on sufficient evidence from the count and denominator for appropriate scoped abstentions on restricted evidence. Retain malformed, failed and missing-evidence outcomes and reject a dropped or duplicate row or mismatched answer digest. Preserve unavailable provider measurements as unknown. These deterministic fixtures establish scorer behavior and supply no agent-benefit or token/time savings estimate.

## Risks and reversal

A repeated public study can overfit its visible labels. Publish the fixture as one independently authored benchmark case and keep later agent trials separate. Review citation alternatives and ensure the restricted allowed bytes do not establish the withheld fact. If independent review finds leakage or ambiguous support, retain the published evidence and version a corrected oracle separately before a new trial. Never edit a frozen label to pass a candidate.

## Frozen inputs and release sequence

The independent labeler sealed the complete prompt, source identities, allowed alternatives, per-view answers and controls before registration. The durable freeze.json records the SHA-256 and serialization. Implement and commit the generic grading rules on an unrelated toy fixture before copying the exact sealed bytes into the evaluation directory. The reviewer verifies the publication hash and source views independently. If the held-out replay finds a bug, retain the failed grade and label any later attempt as post-reveal. Never adapt the oracle to the implementation.

The v1 pack has metadata, prompt, files, anchors, facts, views and controls. File entries contain path, Git blob, SHA-256 and byte length. Anchors contain a file key, one-based inclusive line range and zero-based half-open byte range. Facts list their required anchors; covering citations may use enclosing ranges or the permitted union of ranges on the same file. A view lists allowed files, supported facts and unknown facts. This schema describes the adapter inputs without identifying the evaluation question. Fix the projection from blinded answers and per-claim judgments to each required fact in the generic rules before reveal.

The authoritative results publication is issue #225, pinned by this contract for ordinary controller verification. Link that receipt from #174 during integration handoff.
