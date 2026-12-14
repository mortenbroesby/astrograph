## Why

A developer should be able to follow one problem from a failing action to verified behavior on the shipped revision, including an honest decision when an experiment fails. Our [delivery history](design.md) includes a verifier demanding a future merge, rejected reports for correct negative controls, repeated PRs with identical code and a real search regression caught by review.

## What Changes

- Make the developer action, observable result and strongest counterexample the starting point for each delivery. Require independent proof on the candidate and separate proof after integration.
- Bind evidence to stable criteria. Distinguish broken software, incomplete evidence, broken contracts, infrastructure failures and valid negative experiments.
- Preserve delivery continuity across in-scope corrections and reviewed successors. Show ownership, eligibility and the next unresolved product question on resume.
- Teach planning, implementation, review and recovery through the existing instructions and skills. Require regressions and subsequent field evidence before closing recurring friction.
- Measure success by usable outcomes and decision quality. A smaller PR count, lower token use or a green controller alone cannot close this epic.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `engineering-coordination` — add staged evidence, decision rules, continuity and end-to-end acceptance to the existing controller workflow.

## Impact

The epic changed the engineering queue, trusted Python controller, gate, role prompts, skills and OpenSpec delivery records. Existing receipts, permissions, independent review, CI, owner holds and product priorities governed delivery. The [story checklist](tasks.md) records the approved sequence and the [closeout](tasks.md#epic-closeout) records the evidence and owner decisions. Changes to autonomy, recovery authority or material scope still require explicit owner decisions.
