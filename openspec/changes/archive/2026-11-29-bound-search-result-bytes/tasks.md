## 1. Enforce the caller's serialized result budget

- [x] 1.1 Verify the unchanged full result at its exact boundary and one byte above. At one byte below, verify the fitted prefix, truncation metadata and serialized size through the public adapter.
- [x] 1.2 Exercise the protocol minimum, partial coverage, invalid arguments and tool errors. Check a deliberate undercount against the independent wire measurement and record review evidence.

[PR #189](https://github.com/mortenbroesby/astrograph/pull/189) records independent review, the character-count mutation and raw serialized-result measurements.
