## Context

The [Express pilot](../../../engineering/backlog/174.md#direct-caller-traversal) found a concrete precision error and an alias recall gap. Existing Oxc parsing and semantic bindings support a local experiment.

## Goals / Non-Goals

Support the caller request for one selected function in the active checkout. Multi-hop paths and dynamic dispatch remain separate decisions.

## Decisions

Reuse the existing source reader, Oxc and local import resolution. Identify a target from the compatible symbol identifier and verify each call against that binding. Start with direct identifiers, immutable local aliases and statically named local imports. Associate a call with its enclosing caller. Bound output and disclose incomplete coverage. Use the same source bytes for verification, excerpt and coordinates.

## Risks / Trade-offs

Shadowing and member access can produce plausible false edges. Ambiguous symbols and unsupported dynamic calls require explicit limits. Rewalking a checkout may increase latency; record measurements before choosing an index.
