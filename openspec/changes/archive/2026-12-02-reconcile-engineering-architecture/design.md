## Context

The accepted engineering-coordination capability covers claims, verified outcomes, launch readiness, scope pins and diagnostics. Active recovery and publication changes own narrower controller behaviors. This delta adds the criteria for judging the complete workflow.

## Goals / Non-Goals

Make it possible to review the path from an approved outcome to integration or durable handoff. Runtime construction, product benchmarks and deployment approvals stay with their existing owners.

## Decisions

Maintain the architecture map in [the engineering design](../../../../engineering/DESIGN.md#developer-agent-system). Use the clone-wide ledger for ownership and GitHub for cross-clone coordination. Treat the reviewed controller and pinned acceptance criteria as the trust boundary. A worker cannot grant itself new permissions or approve its own candidate.

Reuse historical receipts where they establish the required behavior. Run a fresh bounded demonstration only for missing evidence. Track the next decision in the existing priority index.

## Risks / Trade-offs

A successful integration can hide retries and human assistance. Inspect attempt history before reporting autonomy. A controller test can establish rejection of a bad input while leaving actual recovery by an agent untested. Record both results separately.
