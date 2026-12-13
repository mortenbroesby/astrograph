# Proposal

## Why

All four attempts in the [focused TypeScript trial](../archive/2026-12-13-qualify-focused-typescript-tool-offer/tasks.md) matched the frozen tool offers, but ambient Codex instructions invalidated the ordinary prompt in every first request. Verify the complete effective request before committing a one-shot slot so future comparisons under [#225](../../../engineering/backlog/225.md) and [#458](../../../engineering/backlog/458.md) start with the intended treatment.

## What Changes

- Add a deterministic preflight for a pinned stock Codex CLI configuration, using a local loopback endpoint to capture the real first inference request without running inference.
- Compare the complete captured request and effective launch conditions with an independently reviewed freeze. Require a matching preflight before the tested reservation path can reserve a new scored slot.
- Provide offline replay of the pass and rejection evidence with fixtures safe to share.

## Capabilities

### New Capabilities

### Modified Capabilities

- **benchmark-entrypoint** gains a complete-request preflight prerequisite for new scored benchmark slots that adopt it.

## Impact

The change extends the existing Python benchmark harness and evidence convention. The implementation and verification use an unscored fixture, and the historical focused-trial slots and product launcher defaults are preserved.
