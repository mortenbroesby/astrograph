# Tasks

## 1. Freeze the fixture and labels

- [x] 1.1 Pin the archived fixture bytes, exact prompt, runtime and independent labels before comparing repairs. Verify Node observes public/direct `base/2` originally and public `retargeted/2` with direct `base/2` after the manifest retarget.

## 2. Qualify the controls

- [x] 2.1 Verify both active-target ceiling repairs pass the public quantity matrix and preserve the direct consumer. Require exact current caller, export, target and direct binding evidence.
- [x] 2.2 Show that nearest rounding, floor-plus-one, the identical old-target fix and the two-target edit fail for the expected reasons. Challenge stale, changed and incomplete current-source evidence even when executable behavior passes.

## 3. Retain the verification

- [x] 3.1 Add the permanent test and run the executable controls in CI with a supported installed Node version. Verify two read-only evidence replays emit the same complete control results without Node or temporary storage. Link the frozen labels, commands, retained evidence and independent candidate review.

## Verified delivery

[Admission #687](https://github.com/mortenbroesby/astrograph/pull/687) froze the prompt and independent labels. [Implementation #689](https://github.com/mortenbroesby/astrograph/pull/689) passed independent review and [CI](https://github.com/mortenbroesby/astrograph/actions/runs/49136125605) at `4cfee847`. The first controller verification accepted all three criterion IDs.

All seven [tests](../../../../tests/test_workspace_repair_controls.py) passed again on merge `ab641b89`. The [executable run and two offline replays](../../../../benchmarks/workspace-repair/README.md) produced byte-identical reports on Node 24.13.0. Two valid repairs passed. Four faulty repairs and three source challenges failed. The [observations](../../../../benchmarks/workspace-repair/evidence.json) cover trusted controls. A real agent patch on this task remains unmeasured.
