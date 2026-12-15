# How to investigate one developer action

Use these headings in the existing comparison library. Keep the question
small enough that a second reader can tell what would change your mind.
[Area 1](jcodemunch/indexing.md) is a worked example.

## Goal and stopping rule

A developer needs ___ in checkout ___ after ___. The first acceptable
answer must include ___. Stop at that answer or ___ calls, ___ response
bytes or ___ seconds. A refusal is acceptable only when ___.
Write the prediction and a concrete result that would refute it.

## What we already know

Link the capability, prior evidence and version. Identify the one missing
observation. Say what can be reused and what changed. Follow the
[clean-room rules](../.agents/instructions/clean-room.md).

## Freeze before measuring

- Pin binaries, published references, actual tool offers, configuration,
  process history, permitted inputs, hashes, edits and isolated roots.
- Label source, owners, alternatives and exclusions independently. Reserve
  unseen cases. Name the correct answer and the most persuasive wrong one.
- Specify equivalent routes, repetitions, order, ceilings, primary measure,
  meaningful benefit and protected controls. Separate exploratory follow-ups.

## Results and challenge

| Condition and version | Correct / attempted | First correct step | Total calls, bytes and time | Wrong answers, refusals and unknowns |
| --- | --- | --- | --- | --- |
| Baseline | | | | |
| Changed condition | | | | |
| Recovery including earlier work | | | | |

Link the replay and reviewer. Include setup, waits, errors and failed attempts.
Challenge the scorer with a false positive and a valid alternative. Keep raw
captures private. Apply the [decision rules](../openspec/changes/qualify-jcodemunch-parity/design.md#decide-per-action)
per action. Distinguish the verified observation, whether the developer
finished, and the decision for Astrograph. Name the result that reopens it.

## Roadmap and handoff

| Horizon | What decision can we make? | Evidence required to finish |
| --- | --- | --- |
| Short · now | Smallest useful action based on the observed gap | Public regression or reproducible workflow |
| Medium · next | Test the largest remaining uncertainty | Matched comparison and stop threshold |
| Long · conditional | Larger change only if the previous test warrants it | Independent verification, integration and installed replay |

For each row identify the owner, dependencies and what to retain if the
test fails. Mark the task done or blocked in its existing record. Leave
the next reader one concrete first step and a warning about misleading
evidence. A completed investigation can recommend keeping the product as is.
