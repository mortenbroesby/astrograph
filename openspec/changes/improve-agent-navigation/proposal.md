## Why

An agent can locate a function and still lose the investigation on the next step. A long body can disappear, a returned caller can be impossible to reopen, and an empty reference list can conceal unsupported syntax. Success means the agent can cite the right current code, explain the connection, or say precisely what remains unknown and follow a useful lead.

## What Changes

- [Eight stories](tasks.md) follow one investigation from a definition to its consumers. Start with reopening a large definition in TypeScript and Rust. A shared failure here needs no new grammar.
- [Design and comparison protocol](design.md) give each story a starting hypothesis, a way to challenge it and a small paired example. Use Rust to challenge shared behavior and C to exercise the boundary of language support.
- [Acceptance scenarios](specs/agent-navigation/spec.md) describe what the agent must be able to establish. A correct refusal protects against a false claim. Record whether it also lets the agent continue.

## Capabilities

### New Capabilities

- `agent-navigation` covers the handoff between discovery, reading and relationship operations across CLI and MCP.

### Modified Capabilities

None in this planning draft. Reconcile affected operation specs when promoting each slice. Keep existing coverage limits explicit until its delta is approved.

## Impact

Proposed under [#458](../../../engineering/backlog/458.md). Stories 1 and 2 start with the linked baseline cases. The engineering queue governs implementation. Keep #962 and its held Rust inline-module work separate. No benchmark campaign, parser decision, new C grammar, release or change to the Rust lint rules.
