## Context

The controller has access to the owning thread identifier and repository state. The supervising agent receives the user's decision in chat.

## Goals / Non-Goals

Preserve the original review and use one explicit decision to recover its exact successor. Keep the claim reserved while replacing the active review state.

## Decisions

- Record the chat approval in a local receipt outside the worker checkout. Treat the supervising agent as the source of the decision.
- Check the claim, previous and proposed revisions, evidence digest, owner, prior submission scope and live processes under controller locks before changing state.
- Preserve the original archive. Reuse the existing single-attempt, exact-head verification path.

## Risks / Trade-offs

The controller can verify the receipt's scope and owning thread. The supervising agent is responsible for faithfully recording the actual chat decision.
