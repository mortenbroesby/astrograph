## 1. See which links a local edit changed

- [x] 1.1 Run the installed CLI and MCP call routes on the original, edited and shifted pilot sources. [Baseline](baseline.json)
- [x] 1.2 Compare the local committed and live versions of one tracked call chain using verified current binding analysis.
- [x] 1.3 Verify additions, removals, redirects and versioned citations. Confirm a line-only edit gives zero changes and preserve linked-checkout isolation and explicit unknowns.
- [x] 1.4 Pass the exact native tool schema and installed replay. Repeat the focused replay after integration.

## Delivery evidence

[#585](https://github.com/mortenbroesby/astrograph/pull/585) added the call-chain comparison. The locked install from merged main at `88be63d6cb21e6c2b44c5897f7e0bd13cc77f08c` passed the frozen addition, removal and redirect with exact before and after citations through CLI and MCP. It verified linked checkouts, line-only edits, UTF-8/CRLF, regular Git blob mode, source and response limits, and ambiguous pairing. The native run retained 31 frozen observations. The independent replay also verified commit pinning while HEAD advanced on the reviewed tree.
