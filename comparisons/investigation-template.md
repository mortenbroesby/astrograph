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
captures private. Apply the [decision rules](../openspec/changes/archive/2026-12-15-qualify-jcodemunch-parity/design.md#decide-per-action)
per action. Distinguish the verified observation, whether the developer
finished, and the decision for Astrograph. Name the result that reopens it.

## Roadmap and handoff

Give each backlog item a stable ID and link to it from the evidence.
Use the [retrieval roadmap](../engineering/backlog/174.md#retrieval-roadmap)
as an example. For each item record the following.

- **Problem and owner.** Classify a confirmed defect, missing developer
  action, protection gap or untested hypothesis. Identify the affected
  subsystem. State the expected and actual result.
- **Reproduction and recovery.** Give a minimal fixture, edit, public
  commands and wrong answer. Show how to retrieve the right evidence today
  or say that no route worked. Link the responsible code when established.
- **Correction and exit test.** Name the smallest change worth trying,
  the negative control, measurable threshold, compatibility checks and
  what to keep if the change fails.

Schedule immediate regressions and workarounds first. Tie medium-term
changes to a reproduced failure or measured waste. Give every longer-term
proposal a prerequisite and cancellation condition. A horizon without
evidence can stay empty. Keep the next task and remaining owner decisions
in the existing backlog. A roadmap entry alone never counts as a fix.
