## 1. Receive the relevant evidence from a file already found

- [x] 1.1 Freeze the source labels before running the baseline. Reproduce the FastAPI and Zustand wrong-excerpt cases and preserve the successful implementation, literal and explicit-test controls.
- [x] 1.2 Implement bounded within-file selection in the existing shared search path and recover the FastAPI filter condition plus separate held-out evidence.
- [x] 1.3 Verify exact coordinates and current bytes, fixed file order and response bounds, edit freshness, and the literal and test-intent controls. Record any cases that still miss.
- [x] 1.4 Pass exact-head CI and independent source verification, then replay on merged main and update the capability inventory.

The merged tree at `ba320de153732add2c9d8b4cc20f973543705cda` matched the independently reviewed candidate. Merged CLI and MCP replay recovered six of seven frozen labels, up from three, with exact bytes, unchanged file order and the original response limits. The recovered evidence covers the FastAPI filter at 288–297, Zustand migration at 266–276 and Zustand hydration at 316–318. The async migration test still returns 301–312 and misses the assertions at 342–346. Scan and persistent-index edit replays agreed with the respective linked checkouts. [Merged implementation](https://github.com/mortenbroesby/astrograph/pull/520) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47618990574)

The independent reviewer rejected the baseline miss and incorrect-source controls. Hosted Linux passed 368 product, 63 runner and 12 gate tests with zero skips. The local gate had the existing macOS byte-filename skip. Comparative agent effectiveness and ordinary Restart citation completeness remain open.
