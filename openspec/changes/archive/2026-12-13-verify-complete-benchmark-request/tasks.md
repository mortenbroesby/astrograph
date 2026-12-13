# Tasks

## 1. Freeze and capture

- [x] 1.1 Pin one bounded stock Codex CLI launch, disposable source fixture and independently reviewed complete first-request expectation. Retain the review provenance before the validating capture.
- [x] 1.2 Capture the actual first inference request at a local loopback endpoint. Verify the complete ordered envelope, including all message roles, instructions and skills, top-level and nested tool schemas, resolved model/runtime and treatment. Observe effective sandbox permissions and isolation, checkout revision and bytes, and budget settings. Record that inference and scored reservations remained at zero.

## 2. Gate and challenge

- [x] 2.1 Enforce the verified evidence at the tested reservation boundary. With disposable state, show matching evidence passes and missing, invalid, stale or mismatched evidence leaves reservation state empty. Exercise a changed runtime, permissions, checkout bytes or revision, budget and treatment.
- [x] 2.2 Reject ambient AGENTS instructions, skill text appended after the closing environment frame, a changed developer message and a changed nested host tool schema with unchanged tool names. Also reject an incomplete capture or unverifiable isolation check.

## 3. Replay and record

- [x] 3.1 Have an independent verifier replay the positive and negative verdicts offline from the frozen expectation and safe fixture evidence. Verify no client launch or provider traffic during replay and check that reports contain no credentials or private content.
- [x] 3.2 Link the commands, independent acceptance, scope and exact candidate evidence. Verify that the archived four slots and production launcher default are preserved.

## Integrated evidence

[PR #684](https://github.com/mortenbroesby/astrograph/pull/684) merged as `501368a6` after independent acceptance of `810c8c5d` and [hosted checks](https://github.com/mortenbroesby/astrograph/actions/runs/49131946125). The [freeze](../../../../benchmarks/complete-request-preflight/evidence/freeze.json) records the reviewed reference, effective fallback metadata and context. The first proposed freeze omitted these effective settings and was rejected before validation.

The [host replay](../../../../benchmarks/complete-request-preflight/README.md#retained-observation) passed clean and rejected the injected global instruction before reservation. All 14 [controls](../../../../tests/test_complete_request_preflight.py) passed again on the merge. The private read-only comparison matched each wire request to its trace. The native offer had seven tools. Nested schema drift was synthetic. No scored or provider equivalence claim follows.
