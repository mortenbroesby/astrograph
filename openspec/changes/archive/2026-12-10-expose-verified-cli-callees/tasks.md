## 1. Discover the verified callee of an exact selected declaration in CLI

- [x] 1.1 Reproduce the CLI handoff gap using the verified original and retargeted Restart selections. [Baseline](baseline.json)
- [x] 1.2 Add the direct CLI operation over the shared lookup and expose it in CLI help.
- [x] 1.3 Verify exact CLI and MCP call and destination evidence, stale selection rejection and same-name controls.
- [x] 1.4 Verify the locked-installed candidate and exact-head CI before integration.
- [x] 1.5 Repeat the installed replay after merge and record the result.

[Implementation and installed replay](https://github.com/mortenbroesby/astrograph/pull/607) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/48551270863)

The locked install from merged main at `5dc3ff759bd0d139766044a28c9d896e97161d2b` reproduced exact CLI and MCP call and destination evidence in both Restart checkouts. It verified stale and shifted IDs, checkout identity, supported long IDs and the configured response cap. The replay rejected an injected call-site offset.
