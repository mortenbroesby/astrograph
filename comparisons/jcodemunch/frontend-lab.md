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

## Relationship baseline before shared indexing

**All three Astrograph builds missed the same two references.** Preparing declarations twice left the result unchanged. Changing only two import specifiers recovered both references, but neither caller analysis added a named edge. Preserve these as separate tests of discovery, configuration limits and callback handling.

Replay the [five questions](#five-questions) with Python 3.14.4 on Intel macOS against tree `48cf57078af22a87803f92059ccc4e4478211380`. Verify every path and blob with [full_corpus.py](../../benchmarks/full_corpus.py). For each row below, start a new stdio server with its own export and private cache, except that the prepared row reuses the full row’s checkout and cache after server exit. Use `path::name#function` for `find_references`, incoming `get_call_hierarchy` at depth one and `find_call_impact` at maximum depth one. Run the [interventions](#interventions-on-51e6840a) independently.

| Checkout | References | Named hierarchy sites | One-hop impact sites | Hierarchy configuration stops |
| --- | ---: | ---: | ---: | ---: |
| Full export with empty Git repository | 12 | 3 | 3 | 5 |
| Same export after two preparations | 12 | 3 | 3 | 5 |
| Twelve files | 12 | 3 | 3 | 0 |
| Full export with workspace link | 12 | 3 | 3 | 5 |
| Full export with relative imports | 14 | 3 | 3 | 5 |

Each initial preparation wrote 328 records. Its repeat reused 328. Six files remained unprepared both times. All 15 responses on the original export and all 15 after preparation reported partial coverage in each build.

Two smaller tests distinguish the failures.

- With zero or 15 earlier directories, all three tools found the single named call. At 16 and 17, only hierarchy lost it and reported a configuration limit. A missing caller under this limit cannot establish absence.
- Import the same function into a second file. Call it in a named function, invoke it inside an anonymous arrow passed to `map` in another function and return the function value in a third. References reported all three uses. Hierarchy and impact reported only the first call. The nested invocation is missing. The returned value should never add a call edge.

### Check the evidence

Freeze the question labels and the input-derived identifier spans before running the three controls. At each labeled line require one occurrence of the selected identifier immediately followed by an opening parenthesis. Score the eight production and six test sites by symbol, path, inclusive lines, half-open byte range and exact excerpt. Adjust offsets from the edited source in the relative-import control. Check target and caller identities separately. Require all expected replies even when no sites were returned.

The private grader rejected 14 alterations of the current run. They covered missing and duplicated replies, an import counted as a use, a changed symbol, path or line, a truncated identifier, omitted and duplicate sites, swapped hierarchy and impact owners, a shortened destination, a value presented as a call and a hidden budget stop. This grader freezes observed behavior for comparison. An improvement requires reviewing the specific changed sites against source.

Each build produced 92 records from the public adapters. The private receipt digest covers the 89 intervention and preparation records followed by the three callback-control records in JSON Lines order. The current product source at `3a3eb215` was unchanged from `cafd3294`. No new comparator or timing result is claimed.

| Build | Binary SHA-256 | Receipt SHA-256 |
| --- | --- | --- |
| npm 2.4.0 | `3442e797f82b40ac0997508fa17cfc7db1a538cb77e277b139dd2c70c7cdd27d` | `c6d0368fdd67c2327932e38727c967640ba7e4c52fa26c9d6b7b5959b7a24695` |
| `51e6840a` | `7d9eced43ec662cce2542edf3f5a4fdb05676a5bbd0a6cc3aefd68f994801e30` | `e5fe5a8a9244267d29d2559ee061b6bcd232780a127fe862ac1e87007db256b5` |
| `cafd3294` | `ea089f2d164db06098193b863ef31a0502f36810743d71ddb86749d7850ee9dd` | `3638fdb4b8c57eddc22c8e0e14b00155dad2263e2deccf705e8633cb3d4e07ae` |

Private automation SHA-256 prefixes are `879d045b32f89835` for interventions, `350f8fb392c6d4dd` for callback controls, `caff259bfe7f4563` for the span manifest, `81a1fc329f036297` for the grader and `503119445e1c8fe7` for negative controls.
