## 1. Direct references

- [x] 1.1 Replay [the baseline](design.md#context) on npm 2.3.0 and pinned main via CLI and MCP at 0, 15, 16 and 17 directories.
- [x] 1.2 Add executable CLI and MCP regressions for the budget boundary. Preserve relevant direct references within existing budgets. Check mixed imports, aliases, shadowing, peer modules and genuine exhaustion.
- [x] 1.3 Independent review and [hosted checks](https://github.com/mortenbroesby/astrograph/actions/runs/49341535129) passed for [#739](https://github.com/mortenbroesby/astrograph/pull/739). [Merged replay at a5c05fbe](https://github.com/mortenbroesby/astrograph/issues/735#issuecomment-7707495367) retained the direct use through 17 unrelated directories.

## 2. Impact and named re-exports

- [x] 2.1 [Direct routes and second-hop replay](https://github.com/mortenbroesby/astrograph/issues/735#issuecomment-7708457031) passed after [#742](https://github.com/mortenbroesby/astrograph/pull/742).
- [x] 2.2 [Single-hop regressions](https://github.com/mortenbroesby/astrograph/pull/743/files) and [hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/49360296441) passed.
- [x] 2.3 [Relevant importer exhaustion and small responses](https://github.com/mortenbroesby/astrograph/pull/742) retain scoped guidance. [#743](https://github.com/mortenbroesby/astrograph/pull/743) also preserves the verified prefix for forwarding modules.

## 3. Field evidence

- [x] 3.1 [CLI and MCP comparison with npm 2.3.0](https://github.com/mortenbroesby/astrograph/issues/735#issuecomment-7709736266) passed on the merged build.
- [x] 3.2 [Sanitized forward controls](design.md#forward-import-control) isolate directory imports, ambiguous targets and unsupported forms. The original import spelling, configuration and cause remain unknown.
- [x] 3.3 [#735 replay at 3dd51a5a](https://github.com/mortenbroesby/astrograph/issues/735#issuecomment-7709736266) records both consumer routes and the outstanding application-specific evidence.
