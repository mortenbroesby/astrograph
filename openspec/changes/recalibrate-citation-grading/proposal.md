## Why

The first calibration and its plaintext replication disagreed on three corroborating-citation cases. The exact-head review reproduced both panels but could not independently establish the original packet's pre-opening freeze or the original reader inputs. [Verification record](https://github.com/mortenbroesby/astrograph/issues/299#issuecomment-7263614831) · [Historical candidate](https://github.com/mortenbroesby/astrograph/pull/338).

## What Changes

Preregister a new, held-out calibration with externally timestamped digests and inspectable reader inputs. Reproduce the historical scorer's verdicts on the fresh cases and compare them with independently sealed adjudications. Treat this as a new proposal, not a recovery attempt on #338.

## Capabilities

### New Capabilities

- `citation-grade-calibration`: Independently replayable, prospective citation calibration. This is the proposed successor to the still-unintegrated change of the same capability.

## Impact

Benchmark design and acceptance evidence for #299, #225 and #239. No product changes, grader adoption, historical regrading, or changes to the existing claim are part of this proposal. Promote this contract only after the controller owner reconciles the held claim.
