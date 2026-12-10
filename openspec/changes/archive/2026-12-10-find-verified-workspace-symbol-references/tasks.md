## 1. Find the sites that use a verified workspace export

- [x] 1.1 Reproduce the missing reference for a workspace call already verified by call tracing. [Baseline](baseline.json)
- [x] 1.2 Return verified workspace use sites through the existing reference reader with exact source and manifest evidence.
- [x] 1.3 Confirm callback and value sites, unused and shadowed controls, linked retargeting and complete response bounds.
- [x] 1.4 Verify the locked-installed candidate and exact-head CI before integration.
- [x] 1.5 Repeat the installed replay after merge and record the result.

[PR #603](https://github.com/mortenbroesby/astrograph/pull/603) passed independent verification and exact-head CI. The locked install from merged main at `a7a2b5cac8d0e5e6d29fa307f1ab1fb92252256c` returned exact call, callback and value sites with current import and manifest evidence. It preserved the relative use, excluded shadowed and unused bindings, and kept complete rows within the response budget. The replay retained valid rows after 65 unrelated package imports and matched 31 frozen native observations.
