## Context

The original and edited Restart sessions both read the button on their fourth call. The original source range was 108–174 and the edited range was 110–185. Each exact range contains one click handler. Replaying all five searches those sessions selected with the opt-in prototype exposed no active hook return. An explicit occurrence search returned the verified connection on both versions. [Ordinary run and source labels](../../../../benchmarks/frontend-lab/control-source-continuation/ordinary-restart-acceptance.md)

## Decisions

- Analyze only a successfully read TSX range containing a fully enclosed click handler. Reuse Oxc to prove ownership and the existing import resolver to follow the immutable receiver to the active return in the current checkout. Reject ambiguous ranges, unsupported receivers and inconsistent bytes. Bound per-request work even when no response budget is supplied.
- Keep the requested excerpt and coordinates first. Add one optional relationship with the handler coordinates and exact binding, import and return evidence. Use the existing excerpt for the handler source. Keep all endpoints together and omit the connection if the response budget cannot fit it with the original range.
- Use one source interpretation for the CLI and MCP adapters. Keep the existing JSON content visible to the installed Codex client. Preserve any valid original range at its exact previous budget.
- Pin the two known Restart captures and the independent source labels. The unmodified MCP replies were 2,936 and 3,296 bytes. An offline projection using retained exact endpoints fit in 3,492 and 3,882 bytes. Use 4,000 bytes for the public regression and record the implemented sizes. Fixture regressions and read-only hosted replay establish the product behavior. Later ordinary-agent qualification establishes whether citations improve.

## Risks

A broad TSX read could contain unrelated controls or a partially visible handler. A verified import can also go stale after a source edit. Check the fully contained handler, ambiguity, same-server import retargeting and divergent linked checkouts before exposing the connection.
