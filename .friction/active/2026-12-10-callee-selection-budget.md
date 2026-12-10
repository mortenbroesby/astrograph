# Callee metadata exceeded existing adapter limits

- Tasks `continue-from-verified-callee-destination` and `preserve-evidence-with-callee-selection`
- Held candidate `51ade3d1853099c247233926ad59d90cc0de95b6`
- Replacement candidate `783ff3c7e3bee6581f881a1c8b168e5625cece85`

## Observation

The first contract covered source identity and size ceilings. Its write scope excluded the two adapter renderers. The installed comparison then showed that optional destination selections pushed a previously valid 2,261-byte CLI result and a 1,048,572-byte MCP envelope past their respective limits. The draft stopped before integration. [Held draft](https://github.com/mortenbroesby/astrograph/pull/609) · [Approved successor](https://github.com/mortenbroesby/astrograph/pull/610)

The replacement implementer spent 631 seconds on its attempt. Its draft added an MCP budget argument and changed the default envelope handling. The independent previous-install comparison caught the change. The submitted replacement restored the original schemas and added only fallback behavior inside the existing limits. [Replacement](https://github.com/mortenbroesby/astrograph/pull/611)

## Bounded follow-up

When adding optional source metadata, replay a previously fitting serialized response through each public adapter before freezing the implementation scope. Pin the preexisting over-limit failure and the schema so the draft has executable checks for both sides of the boundary. Compare the next two response-shape contracts with the observed extra admission and correction here. Keep the existing independent review and required CI.
