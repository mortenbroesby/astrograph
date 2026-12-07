## 1. Find a symbol from a partial name

- [x] 1.1 Reproduce an exact-name hit and a partial-name miss through CLI and MCP. Label the expected declaration spans and exclusion cases independently.
- [x] 1.2 Implement ranked declaration discovery in both adapters through the shared registered extraction path. Preserve the exact-name and lexical modes.
- [x] 1.3 Verify the expected ranking and exclusions, exact ranges and owner, cache and linked-checkout behavior, and disclosures under row and byte limits.
- [x] 1.4 Verify the additive mode with the frozen native protocol, preserving the existing observations. Pass exact-head CI and independent source review, then verify the merged results through both adapters.

## Delivery evidence

[#577](https://github.com/mortenbroesby/astrograph/pull/577) integrated both adapters. The installed replay on main at `5dcfe8eef3daf440a8e48cf85aed1b3dcb73daf2` preserved exact source and owners, ranked order, row and byte bounds, a linked-checkout edit and warm TypeScript reuse. The independent verification and hosted native jobs accepted the implementation and all 31 protocol observations.
