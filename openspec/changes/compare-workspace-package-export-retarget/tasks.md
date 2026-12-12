## 1. Reproduce the gap

- [x] Replay the existing workspace fixture through Node and both Astrograph adapters. Preserve the stale-target negative and focused same-source jCodeMunch observation. [Baseline](baseline.json)

## 2. Compare the direct binding

- [ ] Resolve the pinned committed and live literal exports through the selected local workspace package. Report exact caller, declaration and export-map evidence.
- [ ] Verify a manifest-only retarget, the old-target edit that has no effect, and a correct-target edit. Check the unchanged sibling and an unrelated export change.
- [ ] Check unsupported export shapes, mismatched package membership or placement, and stable versioned evidence when HEAD or live inputs change. Preserve same-file and relative redirects and both adapters' response caps.

- [ ] Verify TypeScript export-map resolution is enabled in both source versions. Preserve the supported redirect with exports enabled and withhold misleading evidence when either version disables it. [Compiler trace baseline](exports-disabled-baseline.json)

## 3. Deliver

- [ ] Before integration, pass independent exact-head CI and read-only replay on the locked candidate, with the compiler trace and original fixture controls.
- [ ] After confirmed integration, install the merged revision with the lockfile and replay both adapters. Record the supported scope and remaining cross-file gaps in the existing parity inventory before archiving this change.
