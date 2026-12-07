## 1. Find the named implementations changed by a local edit

- [x] 1.1 Reproduce the two-snapshot symbol workflow on original Python and TypeScript fixtures. [Baseline](baseline.json)
- [x] 1.2 Compare verified functions and supported Python methods in the committed and current versions of a tracked file.
- [x] 1.3 Verify exact before and after citations, method ownership, coordinate-only edits, duplicate declarations, linked checkouts and response limits.
- [x] 1.4 Pass the exact native tool schema and installed replay. Repeat the focused replay after integration.

## Delivery evidence

[#587](https://github.com/mortenbroesby/astrograph/pull/587) added the changed-symbol comparison. The locked install from merged main at `34ad1a88c59eb3b03a043ff5b08f7e205276dd31` passed the Python owner and TypeScript edit fixtures through CLI and MCP. It verified exact Unicode and CRLF byte ranges, linked checkouts, coordinate-only edits, ambiguous duplicates, oversized excerpts, invalid source, and whole-row response bounds. The installed candidate also verified the existing call-chain comparison after both tools began sharing the same committed-source reader. The native run retained 31 frozen observations.
