## Why

Existing grounded-answer trials reject a wrong citation to an answerable question. They do not measure whether an agent answers what the supplied sources support and declines only the remaining part. A shorter refusal can look inexpensive while discarding available evidence. [Stage 0](https://github.com/mortenbroesby/astrograph/issues/174) · [Cost per grounded answer](https://github.com/mortenbroesby/astrograph/issues/225)

## What Changes

- Freeze one independently labeled mixed-evidence question on the pinned public Zustand tree and two explicit source views before adapter development.
- Replay blinded semantic judgments against the permitted source bytes and report grounded answers and appropriate scoped abstentions with separate denominators.
- Exercise controlled positive answers, unsupported assertions, wrong-view citations and blanket refusals without launching a provider.

## Capabilities

### New Capabilities

- `scoped-abstention` grades answers whose available evidence establishes only part of the requested information.

## Impact

A small standalone benchmark and deterministic tests extend the harness. The existing answerable-only studies, their graders and their reports remain reproducible. A real-agent study needs a separate approved experiment after deterministic acceptance.
