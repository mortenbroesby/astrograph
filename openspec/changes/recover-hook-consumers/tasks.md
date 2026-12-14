## 1. Direct references

- [x] 1.1 Replay [the baseline](design.md#context) on npm 2.3.0 and pinned main via CLI and MCP at 0, 15, 16 and 17 directories.
- [x] 1.2 Add executable CLI and MCP regressions for the budget boundary. Preserve relevant direct references within existing budgets. Check mixed imports, aliases, shadowing, peer modules and genuine exhaustion.
- [x] 1.3 Independent review and [hosted checks](https://github.com/mortenbroesby/astrograph/actions/runs/49341535129) passed for [#739](https://github.com/mortenbroesby/astrograph/pull/739). [Merged replay at a5c05fbe](https://github.com/mortenbroesby/astrograph/issues/735#issuecomment-7707495367) retained the direct use through 17 unrelated directories.

## 2. Impact and named re-exports

- [ ] 2.1 Recover direct callers under unrelated importer pressure and test differently named second-hop callers.
- [ ] 2.2 Verify one explicit relative named re-export for references and impact. Check callbacks, renamed exports, ambiguous targets and a live retarget across linked checkouts.
- [ ] 2.3 Verify partial reasons and actionable fallback guidance on both adapters when relevant work exceeds the cap.

## 3. Field evidence

- [ ] 3.1 Recheck search, declaration, range reads and direct imports. Compare exact paths, lines, byte ranges and excerpts on CLI and MCP.
- [x] 3.2 [Sanitized forward controls](design.md#forward-import-control) isolate directory imports, ambiguous targets and unsupported forms. The original import spelling, configuration and cause remain unknown.
- [ ] 3.3 Publish before and after results and reviewed merge links on #735. Keep unresolved observations open.
