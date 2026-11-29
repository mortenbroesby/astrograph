## Context

A relevant file can contain multiple exports. A cross-file explanation needs evidence for the specific binding the caller selected.

## Goals / Non-Goals

Propose one vertical slice for a relative named TS/TSX import, including a local alias, leading to a directly exported declaration.

## Decisions

Schedule after the discovery diagnosis establishes a relationship gap or after a separate labeled task demonstrates it. Reuse the existing parser, selected reads, root checks and result budgeting. Verify the source import syntax and exported binding. A barrel or computed target may be reported unresolved in this slice. The broader behavior-tracing proposal owns multi-hop acceptance.

## Risks / Trade-offs

Filename guesses can select the wrong export. Keep unsupported resolution explicit and verify both ends from current bytes.
