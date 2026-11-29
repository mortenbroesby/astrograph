## 1. Replay sufficient and restricted evidence

- [x] 1.1 Reproduce the frozen source views and verify their allowlists against the independent corpus and oracle identities.
- [x] 1.2 Implement the source and blind-judgment checks, complete-roster replay and separate denominators.
- [x] 1.3 Independently verify positives, accepted alternative, unsupported assertion, wrong-view citation, blanket refusal, missing row and answer-digest mismatch, then replay twice without a provider.

The [authoritative #225 result](https://github.com/mortenbroesby/astrograph/issues/225#issuecomment-7257309043) records the independent source-view, answer and negative-control checks. The generic grader and eight opaque IDs were frozen at `273f23f8`; the unchanged sealed oracle was released at `3d2ce584`. Two offline replays produced SHA-256 `c50c74a5c701c05cb8528894b9dfbee2d78eb195f0a70cb8b9712ab7ab46af6c`. The results describe synthetic scorer controls. Provider measures remain unknown.
