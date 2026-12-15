# From a developer question to a defensible answer

[Developer guide](README.md) · [Decision rules](behavior.md) · [Conflicting evidence](limitations.md)

These are proposed investigation sequences built from the pinned study. Each linked case identifies what actually ran. A sequence can combine separate trials. The stopping condition describes sufficient evidence for the developer, regardless of which tools supplied it.

## 1. Find the implementation that sets a price

**Starting point.** A new agent knows checkout calculates a price. Two files define the same name. The question concerns the value used by checkout.

1. Resolve the active folder with [C13](functionality.md#c13). Check that its identity belongs to the intended checkout.
2. Use [C18](functionality.md#c18) to list definitions. Preserve both paths. Search for the local spelling with [C20](functionality.md#c20) if the original spelling is missing at the call.
3. Read the import and invocation together. Follow any forwarding export to its source. Open the selected implementation with [C16](functionality.md#c16).
4. If the excerpt omits the body, read the surrounding lines with [C17](functionality.md#c17). For a public type question include the overload signatures too.

**Stop when** the call, binding and current return value agree. In [S2](scenarios.md#s2) and [S3](scenarios.md#s3) the domestic result is 17. The international value 41 is correct for a different declaration. [S4](scenarios.md#s4) changes the question to the public contract.

## 2. Recover after a saved edit

**Starting point.** The developer changed 17 to 29. A previous selection still exists.

1. Record the current root and read the changed line directly from the authorized checkout. Keep the old selection available for comparison.
2. Request the saved selection and a fresh lookup separately. Record the results before any attempted recovery.
3. Distinguish the edit notification [C38](functionality.md#c38) from a targeted update [C04](functionality.md#c04). Repeat both reads after the chosen action.
4. If a client deadline expires, reconnect and inspect the project list before retrying. Record any eventual recovery separately from the original response.

**Stop when** the answer cites 29 at the current location. A stale refusal protects the user but leaves the retrieval incomplete. [S5](scenarios.md#s5), [R3](scenarios.md#r3) and [N3](scenarios.md#n3) isolate stale reads, update actions and uncertain completion.

## 3. Scope a rename through an alias

**Starting point.** A developer wants to rename the domestic export while preserving the name used inside checkout.

1. Establish the exact target and test the proposed name for collisions with [C55](functionality.md#c55).
2. List consumers of the file with [C22](functionality.md#c22). Compare them with identifier references [C23](functionality.md#c23) and actual callers [C48](functionality.md#c48).
3. For each file, classify the evidence as a declaration, import, forwarded export, invocation, unrelated mention or unresolved reference. Keep unresolved files visible.
4. Compare the proposed changes from [C59](functionality.md#c59) with that inventory. Inspect which side of the alias changes. Check the unrelated international declaration as a negative control.

**Stop when** every proposed change has a reason and every known consumer has a disposition. In [R1](scenarios.md#r1) the plan preserved the local alias even though the impact preview missed a use. A successful build remains a separate check.

## 4. Review a migration or revision

**Starting point.** A migration report counts a function as present in both trees. The developer needs to know whether its behavior survived.

1. Record the two roots and effective revisions. Stop if a requested earlier revision was ignored or the same endpoint appears twice unexpectedly.
2. Use [C65](functionality.md#c65) to find potential counterparts. Inspect changed declarations with [C43](functionality.md#c43) for indexed states or [C78](functionality.md#c78) for revision differences.
3. Compare the accepted inputs, returned value and affected callers. Account for a renamed equivalent separately from an unchanged name with a different body.

**Stop when** each claim names both endpoints and the specific behavior checked. [R2](scenarios.md#r2) demonstrates a misleading presence total. [R5](scenarios.md#r5) demonstrates a misleading empty difference.

## 5. Decide whether a compact answer is enough

**Starting point.** The agent has a limited reading budget and needs to explain the price to another developer.

1. Choose [C26](functionality.md#c26) for an already selected target, [C76](functionality.md#c76) for a query or [C77](functionality.md#c77) for a task.
2. Mark which of the call, binding and current body are present. Spend any follow-up read on the missing link.
3. Give another reader the answer and its citations. Ask which alternative the evidence rules out and why. Include corrective reads when measuring cost.

**Stop when** the reader can justify the value and reject the namesake. If the budget expires, identify the missing fact. [N4](scenarios.md#n4) supplies the grading rule. Provider cost was outside that trial.
