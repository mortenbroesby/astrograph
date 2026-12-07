## 1. Reuse unchanged declaration evidence across sessions

- [x] 1.1 Reproduce the gap. A fresh second CLI process reuses the labelled TypeScript record and reparses the labelled Python method, with exact source unchanged.
- [x] 1.2 Store and reuse the supported Python declaration records through the existing content-keyed SQLite path for exact and ranked symbol searches.
- [x] 1.3 Verify cold, warm, edited and scan-only results through both adapters. Preserve exact source, owner and omissions, malformed-file coverage, linked-checkout isolation and TypeScript reuse.
- [x] 1.4 Pass the native protocol and installed evidence gates. Repeat the focused replay after integration.

[Baseline replay](baseline.json) records the exact input files, installed candidate, search argument template and native counters. Write the two sources to one temporary checkout with a separate empty cache. Run each suffix twice in fresh processes, using `*.ts` and `*.py` as literal include arguments.

## Delivery evidence

[#579](https://github.com/mortenbroesby/astrograph/pull/579) integrated Python declaration-cache reuse through CLI and MCP. A locked install from main at `e27cfd8cbc54a6215124a0960aa5fac551293cad` passed exact and ranked search across fresh processes, exact UTF-8 CRLF source and owners, both cache modes, malformed coverage, cross-dialect isolation, unavailable storage, and a linked-checkout edit with unchanged size and timestamp. The native replay preserved 31 observations. The predecessor negative confirms that unchanged Python source previously reparsed.
