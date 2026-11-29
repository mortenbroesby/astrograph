# Frontend Lab traversal

Use a local Git object store containing the pinned public [Frontend Lab revision](https://github.com/mortenbroesby/frontend-lab/tree/1f7ac856af8054cdc1fedd9a9d54637fb2415771). An existing clone works even with uncommitted edits or another branch checked out. For a first run, from the Astrograph checkout:

```sh
fixture=$(mktemp -d)
git init -q "$fixture"
git -C "$fixture" fetch --depth=1 https://github.com/mortenbroesby/frontend-lab.git 1f7ac856af8054cdc1fedd9a9d54637fb2415771
cargo build --locked --release
python3 -B benchmarks/frontend-lab/retrieve.py target/release/astrograph "$fixture"
python3 -B benchmarks/full_corpus.py codex 1 --fixture canvas-tv-remote --repo "$fixture"
python3 -B benchmarks/full_corpus.py copilot 1 --fixture orbit-frame-next --repo "$fixture"
```

The runners export the full tree to a temporary directory and verify file membership and Git blob identities. Labels stay in Astrograph. No package installation or fixture application startup is required. Pinning a commit outside the checkout keeps app code and its normal distractors together, works offline after the fetch, and avoids submodule setup and machine-specific symlinks.

| Question | Required traversal |
| --- | --- |
| Canvas TV remote | Shared direction button → TV adapter → demo-kit key mapping → app navigation at the last row |
| Orbit frame navigation | Presentation sender → demo-kit frame listener → walkthrough state transition → reduced-motion scroll effect in Orbit |

**Retrieval.** Each question has four prewritten lexical probes. Each gets up to ten hits and 8,192 result bytes. A hop counts when a single returned excerpt covers the required lines in the correct file. Every returned excerpt is checked against source bytes and coordinates. The runner reports ranks and fails if a previously found hop disappears. In the initial local run Canvas TV covered 2/4 hops and Orbit covered 4/4. The TV adapter and row-bound logic were missed. These probes measure evidence retrieval with known terms.

**Agent traversal.** The native client receives the behavioral question, the intact workspace and its usual local read tools. It selects its own searches. The external scorer checks the four answer fields and a source-exact citation of up to eight lines per hop. The native trial is a baseline for agent discovery. Its runtime and tokens are separate from the scripted retrieval score. Each command prints a JSON record and returns a failure status on an incorrect or unavailable trial.

In one native smoke trial each, Codex on Canvas TV and Copilot on Orbit returned all four requested values. Both failed citation scoring. Codex supplied five citations including a ten-line excerpt. Copilot quoted a closing line beyond its stated receiver range. The first Copilot invocation also found an unavailable CLI shim before retrying with its installed Node runtime. The small sample measures fixture behavior only. [Sanitized native trial records](native-smoke.json)

## Scoped occurrence replay

At base `af53c006`, the frozen stdio baseline reproduced Canvas TV 2/4 and Orbit 4/4. For Canvas TV, exact-file controls still returned only lines 1–12 of the adapter and 37–48 of the navigation file. The former missed the callback on line 15. The latter missed the condition on line 36. Both files were already in the broad results, at ranks 2 and 9.

The replay runs each distinct frozen lexical probe once. For every discovered file under the feature's named demo directory, it requests literal occurrences of the same term. It chooses all paths before the scorer reads the label for a hop. Every call allows ten rows and 8,192 serialized result bytes. Exact excerpts and coordinates are checked against the Git-verified corpus. The compact log retains requests, ranges, source coverage and result sizes. A tool error fails the replay. [Observations](scoped-observations.jsonl)

| Task | Lexical coverage | With follow-ups | Calls including discovery | Rows | Lexical bytes | Total bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Canvas TV | 2/4 | 4/4 | 12 | 40 | 17,728 | 23,976 |
| Orbit | 4/4 | 4/4 | 5 | 31 | 17,186 | 17,999 |
| Birthday House UI use-site span | 0/1 | 1/1 | 6 | 19 | 5,581 | 11,812 |

Canvas TV recovered the two missing spans for 6,248 additional bytes. Orbit's follow-ups cost 813 bytes and recovered no additional hop. Birthday House discovery already showed the distance call. The scoped lookup also included the surrounding release decision required by the frozen oracle. The explicitly wrong same-file darkroom anchor failed the required destination-range check. This scorer tests evidence selection. Verifying the import itself belongs to the subsequent binding contract. [Independent oracle](birthday-house-oracle.json) · [Fresh Codex pilot](scoped-client/README.md)

Run the comparison twice against a local Git store containing the pinned Frontend Lab revision. Each run verifies the full export. The read-only form accepts an existing export and verifies its membership and Git blob identities before making requests.

```sh
python3 -B benchmarks/frontend-lab/scoped_comparison.py target/debug/astrograph /path/to/frontend-lab
python3 -B benchmarks/frontend-lab/scoped_comparison.py target/debug/astrograph target/scoped-review/frontend-lab --export target/scoped-review/corpus | cmp - benchmarks/frontend-lab/scoped-observations.jsonl
```

## Read-only scoped review

The controller prepares two linked worktrees and a mutant binary outside the reviewer session. The check below reads them without modifying the worktrees or enabling the index. It checks exact byte slices and line coordinates on CRLF and multibyte text, distinct live worktree contents, a 320-byte serialized budget, row omission, oversized-file coverage, and rejection of ignored, unsupported and unsafe paths. It retrieves the Birthday House `darkroom` excerpt and checks the frozen wrong anchor against the required `beamDistance` range in the same file. The surrounding excerpt may contain both functions; the labeled darkroom anchor itself is the distractor. This is source evidence, not import binding resolution.

For a disposable fixture, the controller can prepare the exact inputs as follows (choose new absolute paths; `LEFT` and `RIGHT` must not already exist):

```sh
LEFT="$PWD/target/scoped-review/left"
RIGHT="$PWD/target/scoped-review/right"
mkdir "$LEFT"
git -C "$LEFT" init -q
git -C "$LEFT" -c user.name=Fixture -c user.email=fixture@example.invalid commit --allow-empty -qm fixture
git -C "$LEFT" worktree add --detach "$RIGHT" HEAD
LEFT="$LEFT" RIGHT="$RIGHT" python3 - <<'PY'
import os
from pathlib import Path
left, right = Path(os.environ['LEFT']), Path(os.environ['RIGHT'])
(left / 'sample.ts').write_bytes(('// café\r\nneedle first\r\n' + 'padding\r\n' * 20 + 'needle second\r\n').encode())
(right / 'sample.ts').write_bytes(b'needle other worktree\n')
(left / 'many.ts').write_bytes(b'needle\n' * 12)
(left / 'large.ts').write_bytes(b'x' * (512 * 1024 + 1))
(left / '.ignore').write_text('ignored.ts\n')
(left / 'ignored.ts').write_bytes(b'needle\n')
(left / 'unsupported.bin').write_bytes(b'needle\n')
PY
```

Build the candidate normally. In a disposable copy of the same candidate, the controller builds the mutant after changing only `start_byte: hit.bytes.start` to `start_byte: hit.bytes.start + 1` in the response serialization. Retain the patch, build log, CI jobs and local check logs under `target/scoped-review`. Supply the verified pinned corpus export and its Git store as described above. The reviewer can run these commands without writing fixture files:

```sh
LEFT="$PWD/target/scoped-review/left"
RIGHT="$PWD/target/scoped-review/right"
cmp "$LEFT/sample.ts" "$RIGHT/sample.ts"  # expected: differ
python3 -B benchmarks/frontend-lab/scoped_comparison.py target/debug/astrograph target/scoped-review/frontend-lab --export target/scoped-review/corpus | cmp - benchmarks/frontend-lab/scoped-observations.jsonl
python3 -B rust/tests/scoped_review.py target/debug/astrograph "$LEFT" "$RIGHT" target/scoped-review/corpus
python3 -B rust/tests/scoped_review.py target/scoped-review/shifted-astrograph "$LEFT" "$RIGHT" target/scoped-review/corpus  # expected: nonzero, excerpt byte range assertion
python3 -B rust/tests/scoped_review.py target/debug/astrograph "$LEFT" "$RIGHT" target/scoped-review/corpus
```

The mutable `rust/tests/worktrees.py` test additionally edits a worktree between reads and runs in Rust CI. This read-only check compares pre-edited siblings; it cannot establish the timing of those edits. The replay uses scripted probes and independently grades returned spans, and the separate client evaluation and named-import contracts remain open. The Canvas TV improvement and Orbit control above are retrieval measurements, not unprompted client success; the unprompted pilot chose ordinary shell reads, while the directed pilot used Astrograph and had three failed calls.

For exact-head CI evidence, inspect the Rust job steps and log saved by the controller in `target/scoped-review/ci-jobs.json` and `target/scoped-review/rust-ci.log`. The Rust job runs the mutable worktree test and checks formatting, Clippy, compilation and tests on Linux. The mutation diff and build log in the same directory identify the deliberately shifted adapter.

The read-only worktree check also submits two claims of the same Birthday House binding to the repository answer scorer. It extracts three exact source lines for each claim from live results and verifies the pinned Git blob. The beamDistance definition passes. The adjacent darkroom citation fails specifically for missing the required evidence.
