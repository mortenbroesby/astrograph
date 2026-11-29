# Scaling a declaration search on macOS

Increasing the eligible file count from 8 to 128 at **32,768 source bytes** increased cold foreground parses from 8 to 128. Restarting after the first process exited reused every eligible declaration entry in all 20 instrumented trials. A cache hit still involves reading live source for its content identity. This study does not measure how many bytes the OS read.

| Files | Bytes per file | Eligible bytes | Cold parses | Restart parses / reused | Median cold / restart ms, diagnostics off |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 8 | 4,096 | 32,768 | 8 | 0 / 8 | 24.9 / 75.4 |
| 32 | 1,024 | 32,768 | 32 | 0 / 32 | 34.8 / 54.0 |
| 128 | 256 | 32,768 | 128 | 0 / 128 | 70.4 / 69.7 |
| 32 | 256 | 8,192 | 32 | 0 / 32 | 33.6 / 51.5 |
| 32 | 4,096 | 131,072 | 32 | 0 / 32 | 90.7 / 35.5 |

The 32-file fixtures cover a 16-fold change in bytes with the same cold parse count. Their time and CPU observations include other work. At the shared 32-file/32,768-byte point, the four cold differences between diagnostics-on and diagnostics-off ranged from −7.8 to +204.9 ms. Host load, scheduling and OS page cache limit conclusions about elapsed-time slopes. This synthetic TypeScript task measures source retrieval. Model tokens and time to a grounded agent answer require the separate agent suite.

## Replay or repeat

Run from the repository root. Replay uses the standard library, regenerates the fixture identities and grades the retained response lines against the expected anchor. Exit zero means all included arms passed, one means at least one failed arm, and two means invalid or incomplete evidence. Summary output includes arm medians, ranges, paired timing differences, excluded arms and the number of unavailable diagnostics-on counts among valid pairs. A failed arm excludes its entire pair from the paired summaries.

```sh
suite=benchmarks/local-index/scaling
python3 -B "$suite/measure.py" replay "$suite/intel-macos.jsonl"
python3 -B -m unittest discover -s tests -p test_synthetic_retrieval_scaling.py
python3 -B "$suite/measure.py" run "$release" --host-activity "$host_activity" > observations.jsonl
```

The published release is the Intel macOS candidate in the [locked release build records](../resource-trials/builds.json). The executable must match the SHA-256 in [the frozen manifest](manifest.json). Each shape runs four diagnostics-off/on pairs in alternating order. Every arm begins with a new source tree and empty private cache, runs one process, waits for EOF and exit, then runs another against the same source and cache. The 40 arms produced 80 independently graded responses. The runner emits a JSONL header, then flushes one row per completed arm. An interrupted run retains completed rows and is classified as incomplete.

Spawn covers launch through return of Popen. Request covers write through complete line receipt. Eligible latency starts before spawn and ends at receipt of a response that subsequently passes source grading. Graded latency additionally includes client-side parsing and checking the source. Shutdown covers EOF through observed exit. Both conditions collect wait4 CPU and peak RSS for the waited PID, including kernel-accounted descendant work where applicable. Darwin reports RSS in bytes. Parsed/reused counts come from the existing foreground declaration diagnostic, available only in the on arm. Missing counters carry an explicit reason.

A next experiment can hold file count and bytes fixed, vary the fraction of edited files between cold and restart, and observe which entries reparse. Distinguishing discovery, live reading and hashing requires additional measurement at the source-reader boundary. The present data cannot attribute those costs.

## Review the publication

From the repository root, the existing review artifacts under `target/replay-review` provide an offline probe and a recovered receipt (they are local artifacts, not tracked files):

```sh
python3 -IB target/replay-review/probe.py
python3 -B benchmarks/local-index/scaling/measure.py replay benchmarks/local-index/scaling/intel-macos.jsonl
python3 -IB - <<'PY'
import hashlib, json
from pathlib import Path
receipt = json.loads(Path('target/replay-review/recovery.txt').read_text())
comment = receipt['github']['issues/comments/7256436142']
assert comment['id'] == 7256436142
assert comment['html_url'] == 'https://github.com/mortenbroesby/astrograph/issues/238#issuecomment-7256436142'
assert hashlib.sha256(comment['body'].encode('utf-8')).hexdigest() == 'e745848ea05ab22fd5f33afdb30213d3bf7ee909cc7f81a2419742b9088fcf78'
print(comment['body'])
PY
```

The probe checks the first generated tree, a genuine response and a byte-shifted citation. Replay reconciles the roster and summaries. The receipt check hashes the exact UTF-8 bytes of the JSON `body` string, including its final newline. These offline checks verify consistency with the pinned digest; they do not establish that GitHub published the receipt.

For independent online provenance, fetch `https://api.github.com/repos/mortenbroesby/astrograph/issues/comments/7256436142` using a networked client, check its `id`, `html_url`, `issue_url` and `updated_at` fields, and hash its decoded `body` string in the same way. Compare it with the digest above and inspect the [public comment](https://github.com/mortenbroesby/astrograph/issues/238#issuecomment-7256436142). A missing local receipt requires obtaining the artifact from the controller or fetching the public comment; an edited or unavailable comment requires investigation rather than treating a mismatch as proof of publication.
