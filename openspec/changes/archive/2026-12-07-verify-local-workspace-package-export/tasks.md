## 1. Follow a verified named call across a local workspace export

- [x] 1.1 Reproduce the unresolved package route and independently verify original, retargeted and executable coding outcomes. [Baseline](baseline.json)
- [x] 1.2 Verify a literal export of one installed local workspace package through existing call navigation.
- [x] 1.3 Verify exact manifest and final declaration evidence, checkout isolation, unavailable or competing workspace links and unsupported export maps.
- [x] 1.4 Pass the installed CLI and MCP checks and retain the existing relative-import, named re-export and native controls. Repeat after integration.

## Delivery evidence

[PR #591](https://github.com/mortenbroesby/astrograph/pull/591) added local workspace export navigation to CLI call paths and MCP direct callees. A locked installation from merged main at `b4dbbb32569af2c690fec24a87c0caf26b57ea85` passed the original and retargeted Node fixture, the direct relative control, exact manifest and declaration evidence, ten unresolved routes, the earlier named re-export fixture, and 31 frozen native observations. A warm MCP server followed an export edit with unchanged manifest size and timestamp. The patch to the old declaration failed the Node check and the same patch to the current declaration passed. A path that cannot fit all its source evidence reports incomplete.
