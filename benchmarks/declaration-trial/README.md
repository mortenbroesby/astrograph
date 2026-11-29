# Exact declaration lookup trial

The oracle was frozen before the verifier inspected the declaration implementation (SHA-256 `34345cc8896cda80978f4445855227168beb83d2d3af1aec718ea4d7ed643070`). Each mode receives a fresh copy of the same four synthetic files and all seven requests in order through one local stdio server. The sixth request first renames only the picker definition. The fixture deliberately retains a broken file and a usage of the previous name.

Run from the repository root:

```sh
cargo build --release --locked
python3 benchmarks/declaration-trial/run.py target/release/astrograph
```

Every request allows ten hits and 2,048 UTF-8 bytes for the compact serialized tool result. Each citation is checked against the live file's bytes and inclusive lines. For declaration mode the result must cover every expected definition exactly once with an exact declaration excerpt and disclose partial coverage. The TSX case checks the function enclosing the inline callback. The alias case requests the imported name used at a call site. Returning the import as a declaration would introduce a false positive.

The lexical score counts required definitions found and extra hits for the same exact-definition task. Textual references remain valid lexical search results. Neither score establishes semantic edges between files. Result size excludes transport framing. These trials measure tool evidence and budget compliance on synthetic inputs. Agent token use, end-to-end answer quality, latency and monorepo behavior require separate trials.

## Observed results

Both modes recovered all five required definition occurrences across the seven requests. Declaration lookup passed the exact-definition task on seven of seven requests with zero extra hits. Lexical search passed one of seven with ten extra hits across the requests. Declaration mode disclosed partial coverage on every request because the workspace included malformed TypeScript. After the rename it returned only the draft definition for the old name and only the picker definition for the new name.

[Per-request scores](results.json) include result sizes. The largest declaration and lexical results were 552 and 779 bytes, respectively. Neither reached the budget ceiling. Re-run the scoring controls with `python3 -B -m unittest discover -s benchmarks/declaration-trial -p test_trial.py`.
