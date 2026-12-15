# Frontend Lab relationship comparison

[Earlier comparisons](studies.md) · [Relationship coverage](capabilities.md#c48) · [Follow-up work](../../openspec/changes/index-verified-relationships/tasks.md)

**Decision recorded at the baseline.** Retain the checked traversal proofs. Change how Astrograph discovers candidates and represents callback sites. Paying once for declaration indexing alone did not close the gap.

## Five questions

Use the full 566-file [public tree](https://github.com/mortenbroesby/frontend-lab/tree/1f7ac856af8054cdc1fedd9a9d54637fb2415771) from the [existing export protocol](../../benchmarks/frontend-lab/README.md). Verify membership and every blob. No installation. For each declaration, ask where it is used, which sites invoke it and which named callers are one hop away. Count a symbol, file and one-based line once. All fourteen uses happen to be calls. Exclude declarations and imports. Require matching live bytes for Astrograph. Add separate non-call controls before generalizing.

Paths below use TV for `demos/canvas-tv/`, kit for `gallery/demo-kit/` and gen for `turbo/generators/`.

| Function and declaration | Independently checked uses | Astrograph references / hierarchy | jCodeMunch content uses / hierarchy |
|---|---|---:|---:|
| focusKey, kit/focus.ts | TV/remote-pad.tsx 15, TV/use-presentation-handoff.ts 35, kit/focus.test.ts 7 | 1 / 0 | 3 / 0 |
| createWalkthrough, kit/walkthrough.ts | kit/use-walkthrough.ts 17, kit/walkthrough.test.ts 8, 32, 72, 99, 121 | 6 / 0 | 6 / 1 |
| subtitleNavigation, TV/navigation.ts | TV/navigation.ts 34 | 1 / 1 | 1 / 1 |
| validateName, gen/create-demo.mjs | gen/config.js 12, gen/create-demo.mjs 36 | 2 / 1 | 2 / 2 |
| playbackHint, TV/navigation.ts | TV/index.tsx 183, TV/phone-remote.tsx 55 | 2 / 1 | 2 / 2 |

Both Astrograph builds returned exactly 12 use sites across eight of ten symbol-file pairs. Both reported the same three hierarchy and depth-one impact sites, in navigate, createDemo and Selection. jCodeMunch additionally named useWalkthrough, generator and PhonePairing. Neither hierarchy produced an off-label site. Six uses occur in tests. Eight occur in product code, including five inside callbacks. Those fourteen sites are a discovery denominator, not fourteen direct named callers.

jCodeMunch `check_references` surfaced all fourteen lines plus eight import lines. Its `find_references` located the eight imports. These are useful discovery leads with different guarantees from verified binding evidence. No matched jCodeMunch impact or AST visit count was established. Every Astrograph relationship response was partial. Merged impact reported 2,237 unresolved relationships per request across the scan. That count cannot tell the developer how many target calls are missing.

## Cost observations

Local Intel i5-7360U macOS release binaries, public stdio MCP. Run npm 2.4.0, separately invoked jCodeMunch 1.108.501, then [51e6840a](https://github.com/mortenbroesby/astrograph/commit/51e6840ae73e3687ca63ab3624b297ab46215ccd). Use a new private cache and server for each. Index jCodeMunch locally with AI summaries off, verify resolved root and record 437 indexed files and 2,734 symbols. Supply the known function IDs, or identifier for jCodeMunch references. In table order request references, depth-one incoming hierarchy, then depth-one impact or jCodeMunch import discovery. Repeat the sweep twice. Sites were stable across sweeps.

| Arm | Startup ms | Initial index ms | Reference ms | Hierarchy ms | Impact ms | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| npm 2.4.0 | 10 | — | 868 / 848 | 509 / 507 | 807 / 825 | 20.0 |
| 51e6840a | 9 | — | 858 / 825 | 550 / 512 | 1128 / 1039 | 19.9 |
| jCodeMunch | 780 | 2512 | 134 / 131 | 23 / 20 | — | 80.0 |

First sweep / warm median over five / ten requests per operation, including reply delivery. Peak child RSS includes setup. OS caches uncontrolled. This single fixed-order run cannot establish a regression or a portable speed ratio. Investigate impact separately.

## Interventions on 51e6840a

1. **Prepare first.** Initialize an empty Git directory in a new export. With isolated writable storage run two sweeps, close the server, run `prepare-index` twice, then repeat in a fresh server sharing that storage. The first preparation wrote 328 declaration records in 819 ms, the next reused 328 in 108 ms. Six files remained unprepared. All 30 paired JSON responses matched. Second-sweep medians before and after preparation were 823/829 ms for references, 516/515 for hierarchy and 1037/1048 for impact.
2. **Remove unrelated files.** Keep just the twelve distinct declaration and use files. All five hierarchy budget stops disappeared. The exact same three caller sites remained. Changing the two TV focus imports to relative paths recovered both references, with no additional named callers. In four consumer files append a separate named function invoking the imported binding. All four new callers appear. This distinguishes name attribution from import resolution. These are syntax probes, not runnable application builds.
3. **Isolate workspace resolution.** On a separate full export, adding only the root workspace link for `@lab/demo-kit` recovered neither missing reference. On another full export, replacing only the two package imports with relative paths recovered both. The package exports `./focus` to `./focus.ts`. At the tested revision the [resolver](../../src/local_import/workspace_package.rs) requires an installed link and accepts only .mjs or qualifying .js destinations.
4. **Hold callback shape constant.** Export target and other from base.ts. Each of N early sibling directories imports and calls other from a named function. A final z/use.ts imports and calls target from use. At N = 0 and 15 all three queries found the site. At 16 and 17 hierarchy alone returned zero and hit the configuration limit. References and impact kept the site. This is a separate reproducible omission.

Only labels and aggregate observations are recorded here. Keep raw replies and caches private. The original #735 checkout and its unresolved population remain unverified.
