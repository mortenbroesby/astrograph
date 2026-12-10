## 1. Find imports of a verified workspace export

- [x] 1.1 Reproduce the importer gap on an export whose call route already verifies before and after retargeting. [Baseline](baseline.json)
- [x] 1.2 Include static named workspace imports through the shared CLI and MCP reader with exact source and manifest evidence.
- [x] 1.3 Verify unused imports, the relative TypeScript control, linked retargeting, unavailable package links and bounded output.
- [x] 1.4 Verify the locked-installed candidate and exact-head CI before integration.
- [x] 1.5 Repeat the installed replay after merge and record the result.

[PR #600](https://github.com/mortenbroesby/astrograph/pull/600) passed independent verification and exact-head CI. The locked install from merged main at `53c0ffaad9635da300e34f91d1eda2a226d4fd33` returned exact import and manifest evidence, included unused bindings, followed the retargeted export, rejected stale and absent edges, and kept the relative control and complete bounded rows. The coordinate mutation was rejected and 31 frozen native observations matched.
