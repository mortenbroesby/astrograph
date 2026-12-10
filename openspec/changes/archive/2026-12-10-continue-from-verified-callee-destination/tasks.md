## 1. Follow a verified callee into its next call

- [x] 1.1 Reproduce the same-name second-hop gap on installed main. [Baseline](baseline.json)
- [x] 1.2 Return a supported source-bound selection for eligible verified destinations through the existing CLI and MCP lookup.
- [x] 1.3 Follow the exact held-input helper through both adapters. Verify the unrelated same-name declaration, edited linked checkout, stale selection and response limits.
- [x] Verify the exact original evidence at the pinned CLI byte limit and the MCP serialized envelope limit. Retain the old failure when the evidence itself exceeds the limit. [Same-budget baseline](budget-baseline.json)
- [x] 1.4 Verify the locked-installed candidate and exact-head CI before integration.
- [x] 1.5 Repeat the installed replay after merge and record the result.

[Implementation and installed replay](https://github.com/mortenbroesby/astrograph/pull/611) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/48565579173)

The locked install from merged main at `7e78c22f3348fb121c02fdfa12db809b0bf122a4` followed the exact verified destination in both linked checkouts. It preserved the same prior CLI evidence and all twelve MCP calls at their existing response limits. The oversize and shifted-coordinate controls passed.
