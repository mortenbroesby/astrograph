## 1. Find the files that import a module before editing it

- [x] 1.1 Reproduce the gap. Both adapters can follow the known second import and give its retargeted destination, and function reference search returns only its selected function use. [Baseline](baseline.json)
- [x] 1.2 Implement a bounded incoming view for one current module using the existing checked import-resolution policy.
- [x] 1.3 Verify exact specifier source, destination identity, unused imports, decoy rejection, unresolved coverage, output limits and a linked-checkout retarget.
- [x] 1.4 Pass the exact native tool schema and installed replay. Repeat the focused replay after integration.

## Delivery evidence

[#583](https://github.com/mortenbroesby/astrograph/pull/583) added the module importer view. A locked install from merged main at `8022a16e9ad7d4037d8323f8ef172280d18e084f` passed exact quoted specifier paths, source coordinates, ignored and same-name decoys, an unused import, ambiguity, a linked checkout retarget, and the 320-byte response cap through CLI and MCP. Existing forward import and reference tests passed, and all 31 frozen native observations matched.
