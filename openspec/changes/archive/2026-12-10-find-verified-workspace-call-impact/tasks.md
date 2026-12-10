## 1. Find callers affected by a workspace export change

- [x] 1.1 Reproduce the reverse gap against two already verified forward routes. [Baseline](baseline.json)
- [x] 1.2 Include exact workspace call hops in the existing bounded reverse impact lookup.
- [x] 1.3 Confirm direct and two-hop callers, relative control, stale and uninstalled negatives, exact evidence and response limits.
- [x] 1.4 Verify the locked-installed candidate and exact-head CI before integration.
- [x] 1.5 Repeat the installed replay after merge and record the result.

[Implementation and exact-head review](https://github.com/mortenbroesby/astrograph/pull/605) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/48544481588)

The locked install from merged main at `e854b16673c4cbf64002e3a78cf10ef16435d514` replayed both workspace routes and the relative control. It verified exact declaration, call-site and manifest evidence, linked-checkout retargeting, unavailable routes and complete paths within the response budget.
