## 1. Reproduce the gap

- [x] Replay the existing workspace fixture through Node and both Astrograph adapters. Preserve the stale-target negative and focused same-source jCodeMunch observation. [Baseline](baseline.json)

## 2. Compare the direct binding

- [x] Resolve the pinned committed and live literal exports through the selected local workspace package. Report exact caller, declaration and export-map evidence.
- [x] Verify a manifest-only retarget, the old-target edit that has no effect, and a correct-target edit. Check the unchanged sibling and an unrelated export change.
- [x] Check unsupported export shapes, mismatched package membership or placement, and stable versioned evidence when HEAD or live inputs change. Preserve same-file and relative redirects and both adapters' response caps.

- [x] Verify TypeScript export-map resolution is enabled in both source versions. Preserve the supported redirect with exports enabled and withhold misleading evidence when either version disables it. [Compiler trace baseline](exports-disabled-baseline.json)

## 3. Deliver

- [x] Before integration, pass independent exact-head CI and read-only replay on the locked candidate, with the compiler trace and original fixture controls.
- [x] After confirmed integration, install the merged revision with the lockfile and replay both adapters. Record the supported scope and remaining cross-file gaps in the existing parity inventory before archiving this change.

## Installed delivery

[PR #656](https://github.com/mortenbroesby/astrograph/pull/656) merged at
`b43ad8d28c2c1c71cb682ea6f13144c7728df7a0`. [Exact hosted checks](https://github.com/mortenbroesby/astrograph/actions/runs/49002879874)
and independent verification `8286fe6b37394b3870e4a9c14e27befe22b2970fbf6e7c646570540e3f3d1ba7` passed. The locked install produced
binary SHA-256 `39e6edd8cc31e94ffc645a1ddef148bf740f922780875252b7d017469fc87154`.

Both CLI and MCP report one redirect from `base.js` to `retargeted.js` with
exact versioned call, declaration and manifest evidence. Node confirms an
edit to the former destination has no effect, while editing the new
destination changes the result. The untouched checkout and the direct
relative binding remain unchanged. Both adapters enforce the 320-byte
minimum result budget and omit the whole redirect when it does not fit.

The installed replay checks a moving HEAD, manifest and symlink changes
during comparison, historical package self-resolution, duplicate members,
unsupported conditional exports, tracked installation ancestors and
TypeScript mapping overrides. Compiler controls also distinguish disabled and
enabled exports, implicit non-bundler resolution and the Preserve default.
The committed mapping uses the
verified current placement as an anchor. Broader re-exports, installation
topology changes and transitive cross-file comparison remain open. The
same-source jCodeMunch comparison is retained in [the baseline](baseline.json).
