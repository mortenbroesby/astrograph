# Does scope resolution improve navigation from a TSX use?

Tested the Rust implementation at `4b1f99325e533b573c28bfcc3addba3eb5906e46` (#425) against a build that asks Oxc 0.110.0 which import an identifier refers to. Both builds use Tree-sitter for selecting the call or JSX use and extracting the destination. Both use the same local module resolver. The candidate builds on Rust 1.90.

| Through the public MCP tool | Tree-sitter baseline | With Oxc binding |
|---|---:|---:|
| Original and retargeted Browser Instrument and Lunar Lander links | 4/4 | 4/4 |
| Simple aliased JSX handler | 1/1 | 1/1 |
| Imported handler when a sibling component shadows the name | Miss | Exact link |
| Imported handler when an unrelated object has the same property name | Miss | Exact link |
| Correctly declined a shadowed prop, two uses on one line, a type-only import and competing modules | 4/4 | 4/4 |
| Fresh destination after editing an import in a running server | Pass | Pass |
| Malformed importer reports a tool error | Pass | Pass |
| macOS Intel release binary (bytes) | 11,073,512 | 12,265,160 |

The two gains come from deliberately constructed inputs. The official demo controls tie. Every positive result in the scored rows was checked against the expected use, import, destination path, inclusive lines and original file bytes. The synthetic sources contain CRLF and non-ASCII text. The candidate adds four directly pinned crates and 64 previously absent package names to Cargo.lock.

Each timed case used two warm-ups and ten measured requests per arm, alternating order, local stdio, persistent servers, with the Astrograph cache disabled. Timings include traversal and the round trip, and the laptop was shared with a build. They do not establish which parser is faster. Columns below are case, expected outcome, baseline result, candidate result and median milliseconds for each arm.

```text
browser-instrument/original link resolved resolved 12.359 12.755
browser-instrument/edited link resolved resolved 13.498 12.173
lunar-lander/original link resolved resolved 11.408 12.149
lunar-lander/edited link resolved resolved 11.6 11.513
simple alias link resolved resolved 3.527 4.756
sibling/imported link unresolved resolved 3.609 3.51
sibling/shadowed decline unresolved unresolved 2.719 2.802
unrelated property link unresolved resolved 2.905 3.37
ambiguous line decline unresolved unresolved 3.57 2.758
type-only import decline unresolved unresolved 4.12 2.995
live edit: both followed the new destination
malformed source: both returned the expected diagnostic
competing module decline unresolved unresolved 3.783 3.465
```

Reproduce with release binaries from the two revisions. The [fixture builder](https://github.com/mortenbroesby/astrograph/blob/01189710dacacd9a4d434dc2902d9620911ddda5/benchmarks/frontend-lab/trace-held-out-controls/rebuild_fixtures.py) produces the fixture-root argument.

```sh
python3 -B benchmarks/declaration-trial/compare_bindings.py BASELINE_BINARY CANDIDATE_BINARY FIXTURE_ROOT
```

## Oxc-only follow-up

The Rust product now uses Oxc for the importer, use, destination, declaration search and index warm-up. The table above measures the earlier two-parser build. The follow-up retained both shadowing gains and all four demo links. A fresh verifier compared fourteen call and JSX cases through MCP and checked persistent-cache isolation and a same-size rename.

Across seven declaration queries on the original Frontend Lab tree (initialPattern, frequency, stepDuration, toggleStep, songs, Control and useFlight), both builds returned the same eight source excerpts. Coverage improved on six files that previously reported partial coverage. TypeScript's parser independently reported zero syntax diagnostics for each of those files. Malformed files in the frozen declaration trial continued to report partial coverage.
