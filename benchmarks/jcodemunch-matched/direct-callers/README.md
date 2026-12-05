# Direct caller qualification

The public `get_call_hierarchy` action now accepts the pinned depth-one caller request. On Express it returns `json` at line 271 and `jsonp` at line 314 with exact live UTF-8 call-expression spans. A redirect to `JSON.stringify` removes the obsolete relationship in the same server. The pinned comparator reports four original callers, including two property calls to a different target.

The original candidate was submitted as `f4e07dc740e856a0f5fdb860a24d00a175c99ef7` on base `04f0c70ced0aadd6afe685c5f7d370c79b66503b`. Its labels and historical observations are preserved in the successor on approved base `963c90938cf3011089489d9f7e102c411c87eb49`. Commits, remote actions and review belong to the controller. See the successor integration record below; the qualification measurements and gate failure are historical. [Raw observations](results.json), [labels](labels.json), [replay](replay.py), [public regressions](../../../tests/test_call_hierarchy.py).

The identical Express arguments are:

```json
{"repo":"expressjs/express","symbol_id":"lib/response.js::stringify#function","direction":"callers","depth":1,"format":"json"}
```

Both services receive `tools/call` with `name=get_call_hierarchy`. The same `consume` function reads `symbol.name`, `callers[].name`, `callers[].file`, `callers[].call_lines` and `direct_caller_count`; there is no response translation. Original fixture repository IDs require a request-only mapping: jCodeMunch's local index ID versus Astrograph's absolute active checkout. Express uses the same repository ID and exact request on both services. Caller IDs need not match across parsers. Selected IDs support unambiguous named functions only.

## Matched observations

Each row represents one selected target and source state, replayed three times in the same live server. Missing and spurious counts are caller identities, counted once per row, not once per repetition. Multiple calls from one function count as one caller; the TS invoice contains two call expressions on one line. The three observations agreed on fields, quality and token counts.

| Corpus | Source | Tool | Returned | Missing | Spurious | Median ms | Text tokens |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| express | original | astrograph | 2 | 0 | 0 | 215.92 | 404 |
| express | original | jcodemunch | 4 | 0 | 2 | 9.64 | 428 |
| express | edited | astrograph | 1 | 0 | 0 | 211.60 | 319 |
| express | edited | jcodemunch | 4 | 0 | 3 | 9.15 | 428 |
| ts | original | astrograph | 2 | 0 | 0 | 7.81 | 411 |
| ts | original | jcodemunch | 3 | 1 | 2 | 8.16 | 348 |
| ts | edited | astrograph | 1 | 0 | 0 | 5.85 | 340 |
| ts | edited | jcodemunch | 3 | 0 | 2 | 9.71 | 348 |
| js | original | astrograph | 3 | 0 | 0 | 7.72 | 448 |
| js | original | jcodemunch | 3 | 2 | 2 | 8.71 | 346 |
| js | edited | astrograph | 2 | 0 | 0 | 7.70 | 378 |
| js | edited | jcodemunch | 2 | 2 | 2 | 9.16 | 281 |

Astrograph recovered 11/11 labelled caller selections with zero spurious callers and exact bytes/lines for all 13 labelled call expressions across six requests. All call-site excerpts matched independently labelled expressions and the active file bytes. jCodeMunch recovered 6/11 selections, missed five and returned 13 spurious selections. Its line citations stay within current files, but it does not return call-expression byte spans; source-byte equivalence and alias call-site completeness cannot be credited. For example, a direct call and an alias on the same line cannot be distinguished from its line list alone. These totals aggregate repeated selections of two Express callers and five original-fixture callers across edits; they are not 11 independent functions.

Astrograph's original Express spans are `[6421,6461)` at line 271 and `[7465,7505)` at line 314. After the first call is redirected, the remaining span is derived anew from the edited bytes. The UTF-8 fixtures exercise multiple sites on one line and imported/local aliases. Separate public tests exercise CRLF and reject a deliberately shifted byte coordinate. All edited measurements use the same live processes as their originals; jCodeMunch receives an explicit successful public `index_folder` refresh, while Astrograph reads source live.

Latency is request/response wall time, excluding server startup, corpus preparation and comparator indexing/refresh. This Darwin x86_64 run uses an unoptimized Rust debug build; the exact binary SHA-256 and Python version are in the observations. Three consecutive trials are a small sample, not a significance claim. Comparator first-use notices are primed outside measured responses. Token counts use `tiktoken==0.14.0`, `cl100k_base`, each MCP text content item once; schemas, client prompts, model work and JSON-RPC envelope are excluded. Both services use depth one, JSON and the same checkout state, with no truncation on these cases.

## Provenance and boundaries

Express is the full clean repository at `1faf228935aa0a13111f92c28ee795be64ce3f0f`, indexed with jCodeMunch **1.108.473**, AI summaries disabled. Its initial index matches the published **186 files / 1,085 symbols**. Source stays in disposable scratch copies; only derived observations and tiny call expressions are retained here. [Express source](https://github.com/expressjs/express/tree/1faf228935aa0a13111f92c28ee795be64ce3f0f), [MIT license and notices](https://github.com/expressjs/express/blob/1faf228935aa0a13111f92c28ee795be64ce3f0f/LICENSE): Copyright (c) 2009–2014 TJ Holowaychuk, 2013–2014 Roman Shtylman, 2014–2015 Douglas Christopher Wilson.

`fixtures/` and `heldout/` are original Codex-authored source in this change, under the repository's [MIT license](../../../LICENSE). The four heldout files and their labels were written after the initial resolver implementation and before their first product replay; they are separate from implementation regression inputs and Express. They were not authored or graded by an independent person. Subsequent resolver changes addressed reassigned targets, eval and output bounds on separate regressions, without tuning to heldout relationships. This is a tiny labelled holdout diagnostic, not independent review or evidence of accuracy on arbitrary unseen repositories. The controller owns independent review.

Only unwritten named JS/TS function targets, named callers, direct identifiers, immutable `const` aliases and direct relative named imports of directly exported functions are confirmed. Mutable aliases, properties, default/namespace/package imports, re-exports, callbacks and dynamic dispatch are outside the subset. Configuration-dependent or ambiguous local module paths are declined. Files containing eval/with are skipped conservatively. Ambiguous selected names error. Type-only imports do not establish calls. Absence of a confirmed edge is not proof of no runtime caller.

Responses always disclose `coverage=supported_subset`, limits and skipped files. Discovery honors existing ignore, containment, symlink, UTF-8 and 512 KiB file controls. Requests are bounded to 2,000 eligible files, 16 MiB source, 32 alias propagation rounds, 1,000 confirmed call sites, 256 KiB combined call-expression bytes and 1 MiB JSON payload; excessive output errors rather than silently truncating counts. Source files are rechecked before publication; this is not an atomic filesystem snapshot. Concurrent directory/config changes and runtime behavior remain limitations. The measured corpora reported no skipped JS/TS files.

The strongest counterexample is latency: reparsing live Express on every request took about 212–216 ms versus 9–10 ms from the comparator's index. Fixture responses also sometimes use more tokens. This supports a narrowly scoped correctness improvement, not a general speed, token or productivity win. Reverse or narrow adoption if independent labels find a spurious confirmed binding, an obsolete post-edit edge, wrong source bytes, regressions in existing retrieval controls, or if the live parse cost is unacceptable on the intended corpus. Larger corpora, broader call syntax, release-profile measurements and an independently authored holdout are unmeasured.

## Reproduction and verification

Run from this repository root with the pinned comparator runtime and a clean pinned Express checkout:

```sh
cargo build --locked
PINNED_PYTHON -B benchmarks/jcodemunch-matched/direct-callers/replay.py \
  target/debug/astrograph PINNED_JCM EXPRESS_CHECKOUT FRESH_SCRATCH > results.json
```

`PINNED_PYTHON` must provide jcodemunch-mcp 1.108.473 and tiktoken 0.14.0. The replay verifies version, clean Express revision, label digest and binary digest, creates isolated indexes, retains incremental observations in scratch, applies labelled edits and invokes both public tools. It has no network operations. Use a new scratch directory each run. Current raw results came from `/private/tmp/caller-b-matched-verified`; all processes were closed after replay.

The failed developer action was reproduced first against the clean base: `python3 -m unittest discover -s tests -p test_call_hierarchy.py -v` failed all three initial caller cases because the tool response was MCP `-32602`, `Unknown tool`. Later negative regressions first exposed a reassigned exported target still credited through an import, eval changing a supposedly confirmed binding, and unbounded site output; each now passes without relaxing the assertion. Initial results are retained in `/private/tmp/caller-b-red.log`, `caller-b-eval-red.log` and `caller-b-output-red.log` for the controller session (the reassigned-target failure was observed in tool output).

Historical qualification checks (original worktree/base; uncommitted source at measurement):

| Command | Result |
| --- | --- |
| `cargo fmt --all -- --check` | Pass |
| `cargo clippy --locked --all-targets -- -D warnings` | Pass |
| `cargo build --locked` | Pass |
| `cargo test --locked` | Pass: 20 unit, 4 cache, 8 CLI tests |
| `python3 -m unittest discover -s tests -p test_call_hierarchy.py -v` | Pass: 10 public caller tests |
| `python3 -X utf8 rust/tests/worktrees.py target/debug/astrograph -v` | Pass: 16 tests, one filesystem-dependent byte-filename skip |
| `python3 -B benchmarks/selected_stdio.py target/debug/astrograph` | Pass in scan and persistent modes; selected stale-selection invariant from `docs/rust-verification.md` |
| `python3 rust/tests/native_stdio.py target/debug/astrograph` | Caller suite and native source-byte checks pass; existing frozen stdio oracle fails only at `schemas` |
| Pinned matched `replay.py` command above | Pass: 12 tool/state rows, 36 timed requests; all expected byte/line checks pass |
| `git diff --check` | Pass |

**Historical open gate / next owner:** `benchmarks/rmcp-trial/native-contract.json` freezes the complete original tool list, so adding a tool makes `check_contract` fail at `schemas`. That file and `rust/tests/stdio_contract.py` are outside the contract's write roots. Both remain unchanged; the failure was not suppressed. A supplemental exact comparison established that all **31 original stdio observations and all original schemas are identical**, with only the new tool schema added. The controller must authorize and review the additive golden-schema update in the proper scope before the full native gate can pass. No merge-ready or release-profile claim is made.

Other friction: `cargo test` rebuilt the debug executable with a different digest after the first measurement. The retained replay was rerun after all Rust gates, and both its binary and label SHA-256 values were checked against current files. The retained comparator index was incompatible with the pinned 1.108.473 runtime and was rebuilt in scratch. The CLI identity mode is `local`, not `path`; local repository IDs include a path hash, requiring the documented request mapping. An extensionless TS import with both `.js` and `.ts` sibling files is ambiguous, so the positive regression fixture names `.ts` explicitly; a separate negative test preserves that refusal. Indexed-search tools were unavailable, so exploration used targeted native reads. No commits, remote actions or review were performed.

To reproduce the supplemental preservation comparison without changing the historical gate:

```sh
python3 - <<'PYCODE'
import json, sys, tempfile
from pathlib import Path
sys.path.insert(0, 'rust/tests')
from stdio_contract import exercise
expected = json.loads(Path('benchmarks/rmcp-trial/native-contract.json').read_text())
with tempfile.TemporaryDirectory() as folder:
    actual = exercise(Path('target/debug/astrograph').resolve(), Path(folder).resolve())
assert actual['schemas'].keys() - expected['schemas'].keys() == {'get_call_hierarchy'}
actual['schemas'].pop('get_call_hierarchy')
assert actual == expected
print('All 31 original observations and schemas are identical; one added schema.')
PYCODE
```

This comparison is supplemental evidence. It does not turn the failing complete-tool-list acceptance into a pass.

## Successor integration

The successor reproduced the failed action with `python3 -B rust/tests/stdio_contract.py target/debug/astrograph`: the restored candidate failed with `stdio contract differs at ['schemas']`. Before changing the oracle, the new additive-schema test also failed because the caller schema was missing. The correction inserts only the schema obtained from real `tools/list` discovery. All earlier schema entries and all non-schema observations equal the approved base exactly; the oracle text has only 48 inserted lines. `rust/tests/stdio_contract.py` and its semantic and source-evidence assertions remain unchanged.

`rust/tests/native_stdio.py` runs the native source-byte scenario, public caller suite and live wire replay. The suite compares the canonical JSON hash of the previous observations against the approved integration baseline. Tests reject a changed existing schema, changed observation, additional schema, additional observation, removed schema and missing caller schema. Original source-byte negative controls still reject shifted coordinates and changed excerpts. The pinned hash works in shallow release checkouts. Same-file named imports also require the selected function to be exported.

The controller-provided independent original JS/TS fixture and labels were copied unchanged from `target/replay-review/heldout/{site,labels.json}` into [independent/](independent/). These tiny original fixtures were supplied separately from implementation and historical self-authored holdout inputs; they use the repository's MIT licence. Their [replay](independent/replay.py) adapts the controller's `/private/tmp/astro458-caller-regression.py` to this checkout and records source, label and binary digests in [results](independent/results.json). Both selected targets have two original callers and one after a redirect in the same live server: six verified site observations across four requests. Shadowed parameters and property calls are excluded. This is implementer replay of independent labels; independent review remains with the controller.

Checks from `/private/tmp/astrograph-caller-parity-successor`, HEAD/base `963c90938cf3011089489d9f7e102c411c87eb49`, with the uncommitted scoped candidate:

| Command | Result |
| --- | --- |
| `cargo fmt --all -- --check` | Pass |
| `cargo clippy --locked --all-targets -- -D warnings` | Pass |
| `cargo build --locked` | Pass |
| `cargo test --locked` | Pass: 20 unit, 4 cache, 8 CLI tests |
| `python3 -B -m unittest discover -s tests -p test_call_hierarchy.py -v` | Pass: 11 tests, including six oracle mutations |
| `python3 -B rust/tests/native_stdio.py target/debug/astrograph` | Pass: native UTF-8/CRLF evidence, caller suite and all 31 frozen observations |
| `python3 -X utf8 rust/tests/worktrees.py target/debug/astrograph -v` | Pass: 16 tests, one byte-filename filesystem skip |
| `python3 -B benchmarks/selected_stdio.py target/debug/astrograph` | Pass: scan and persistent modes; stale selections row from `docs/rust-verification.md` |
| `python3 -B benchmarks/jcodemunch-matched/direct-callers/independent/replay.py target/debug/astrograph` | Pass: original and edited independent JS/TS labels |
| `python3 -B /private/tmp/astrograph-check-caller-schema.py 963c90938cf3011089489d9f7e102c411c87eb49 target/debug/astrograph` | Pass: independent checker rejected its three mutations and matched live discovery/observations |
| `python3 -B -m unittest discover -s tests -v` | Pass: 313 product tests |
| `python3 -B benchmarks/declaration-trial/run.py target/debug/astrograph` | Pass: all seven declaration cases; lexical comparison retains its diagnostic false positives |
| `python3 -B -m unittest discover -s benchmarks/declaration-trial` | Pass: one scorer test |
| `git diff --check` and changed-path comparison with contract `write_roots` | Pass: no whitespace errors or out-of-scope paths |

The new comparator replay was scheduled after implementation and Rust checks, using the retained pinned 1.108.473 runtime, a fresh scratch directory `/private/tmp/caller-successor-matched-963c9093`, and the same clean Express revision. [Current raw observations](integration-results.json) are separate from the historical results above. The reproduction command remains `PINNED_PYTHON -B benchmarks/jcodemunch-matched/direct-callers/replay.py target/debug/astrograph PINNED_JCM EXPRESS_CHECKOUT FRESH_SCRATCH`.

All 36 timed requests completed. Across the six target/state cases, Astrograph again recovered 11/11 labelled caller selections with zero spurious callers and all 13 labelled call-expression spans exact. Every repetition had no missing/spurious sites or line disagreements. The comparator again recovered 6/11 with five misses and 13 spurious selections. Original Express spans remain `[6421,6461)` at line 271 and `[7465,7505)` at line 314; the edited server drops the first call. Both result files' binary digests match the final local debug executable.

| Corpus/state | Astrograph median ms / text tokens | Comparator median ms / text tokens |
| --- | ---: | ---: |
| Express original | 214.40 / 404 | 9.54 / 428 |
| Express edited | 212.45 / 319 | 9.49 / 428 |
| TS original | 6.44 / 415 | 7.79 / 348 |
| TS edited | 7.27 / 344 | 9.51 / 348 |
| JS original | 7.78 / 452 | 8.45 / 347 |
| JS edited | 7.38 / 382 | 9.27 / 282 |

The protocol and three-repeat limitations above apply. Absolute scratch paths in responses affect fixture token counts. The observed improvement is that the caller operation and unchanged retrieval observations now pass the complete native wire gate; the resolver itself is the preserved candidate.

Limits and reversal criteria remain those measured above: supported JS/TS bindings only, no dynamic dispatch proof, bounded live parsing and non-atomic filesystem reads. Reconsider adoption for any spurious confirmed binding, stale post-edit edge, wrong source bytes, retrieval regression or unacceptable parse latency. No release-profile, cross-platform or general productivity claim is made. The controller owns clean committed-head gates, hosted checks, review and delivery.

Friction: indexed-search tools were unavailable; targeted native reads were used. The existing checklist patch did not apply to the approved base, so the checklist was updated separately while implementation and prior evidence were restored unchanged. The global comparator is 1.108.501; the replay uses the retained isolated 1.108.473 runtime. No dependency, acceptance or source-grader relaxation was needed.
