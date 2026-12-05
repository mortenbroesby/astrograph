# Cache lifecycle default decision

This experiment belongs to `cache-lifecycle-decision`, based on
`4b3ec3998686e20ba68d58fa34f5ba2658a601b5`. The candidate adds opt-in lexical
foreground timings; cache keys, population bounds, lookup policy and defaults
remain as implemented at that base. No eviction policy is introduced.

## Protocol and provenance

`study.py` exports Zustand's pinned Git object and verifies the FastAPI archive
against the existing corpus manifest. Both upstream projects use MIT licenses.
The report records upstream URLs, commits, exported corpus identities, release
binary SHA-256, source overlay and lockfile hashes, toolchain, host and protocol
hash. Upstream bodies remain in disposable local exports; published rows contain
citation coordinates, source-checked result fingerprints and excerpt hashes.
The Zustand revision and LICENSE blob match `heldout-zustand.json`; its three
answer-quality questions are not scored here. `useShallow` preserves continuity
with the existing resource trials. FastAPI uses the middleware lexical query.

Before timing a workload, a separate scan-only sequence freezes its ordered
source-graded fingerprints for every phase. This is a cache-equivalence oracle,
not an independent ranking or answer-quality oracle. Nonempty results use the
existing `search_grade.py`: resolved path containment, exact UTF-8 bytes,
half-open byte offsets and inclusive one-based lines. Empty results retain their
coverage and must match the scan oracle. Lexical FastAPI and lexical/declaration
Zustand run four diagnostics-off pairs, alternating retained/scan order; an
additional pair per workload enables diagnostics in both arms. Every arm starts
with an empty private cache. All rows, including failures, are retained.

Cold includes spawn and the standard MCP initialize handshake. Immediate is the
same query on the same connection immediately after client grading and a
nonblocking cache-size sample, without waiting for the background worker.
Restart follows EOF and observed process exit, so the prior worker has completed.
Edit stays in the restarted process and changes identifier spelling at equal
length while preserving nanosecond mtime. Revert, rename, delete, atomic
same-path replacement, a second divergent export sharing the cache, and an
unavailable-cache regular file each run in a new process. Renaming preserves
bytes. The shared export prepends a comment to the original target. The oracle
replays the same transforms. Query changes for edit/replacement are explicit in
each row. These are source exports, not a simultaneous-editor consistency test.

A failed arm excludes its entire pair from timing summaries. Small samples use
median and range, with paired retained-minus-scan deltas. There is no statistical
performance gate. Replay validates the frozen protocol, roster, every pass and
source-byte grade, oracle fingerprints and finite nonnegative durations, and
recomputes summaries. It verifies retained evidence consistency; it cannot
recheck discarded source bodies or authenticate a fabricated observation.

## Replay and repeat

From the repository root:

```sh
python3 -B -m unittest discover -s benchmarks/local-index/lifecycle -p test_study.py -v
python3 -B benchmarks/local-index/lifecycle/study.py replay benchmarks/local-index/lifecycle/observations.json
CARGO_TARGET_DIR=/private/tmp/cache-lifecycle-target cargo build --locked --release --offline
python3 -B benchmarks/local-index/lifecycle/study.py run \
  /private/tmp/cache-lifecycle-target/release/astrograph \
  /Users/macbook/personal/astrograph-benchmark-material/fastapi-a64dfbbd21a4.tar.gz \
  /private/tmp/astro-copilot-check.8X8gcdDU/zustand \
  benchmarks/local-index/lifecycle/observations.json --repeat 4
```

Substitute local input locations on another machine. The FastAPI archive is the
original publisher's
`https://codeload.github.com/fastapi/fastapi/tar.gz/a64dfbbd21a445288ff583d58e1f646fe6baf3af`,
SHA-256 `c761cadc8b9da9624643f87a123d63cc66fafaad452f135d158f64e355a6ac49`.
The Zustand repository must contain commit
`0ea8be27db13019819fc1c0492e5b672dd7b6f4b`; its working-tree state is ignored.
Do not overwrite a failed report when retrying: use another output name.

## Measurement limits

The opt-in foreground spans count live bytes and time discovery, reads, hashing,
and combined SQLite lookup/checksum/JSON decoding. `pre_rank_us` ends before
ranking; subtracting those disjoint spans leaves path processing, tokenization,
candidate construction, allocation and bookkeeping. The difference between
request receipt and pre-rank additionally includes ranking, hit reconstruction,
adapter serialization, pipe scheduling and measurement overhead. SQLite I/O,
checksum validation and JSON decoding are not separately attributed. Read time
is application elapsed time, not physical disk traffic.

Background extraction and SQLite writes start after response flush, bounded by
4,096 pending entries and 8 MiB per batch. Immediate foreground work can overlap
them. Per-process wait4 CPU/RSS and EOF-to-exit duration include background work;
they do not isolate its CPU or prove that shutdown time equals total worker time.
The `cache_at_receipt` snapshots are sampled after receipt and client grading,
before the next request; they can be incomplete or explicitly unavailable during
creation/locking; after-close snapshots are settled. SQL row/payload counts and
SQLite file sizes measure retained growth, not resident memory or filesystem
allocation. Rows are content-addressed and shared between exports; deletion does
not imply eviction. Diagnostics-on/off comparisons are descriptive under shared
host load, with only one instrumented pair per workload. Native Windows/Linux
and macOS arm64 are not exercised. FastAPI's native Python declarations are
unsupported by the TS/JS declaration extractor and are not represented as a
successful declaration workload.

## Observations and default decisions

[Full run](observations.json) contains 300/300 passing measured responses and
30/30 passing scan-oracle responses. [Pilot](pilot.json) retains another 120/120
measured and 30/30 oracle responses. All reported coverage is complete. There
were no excluded timing pairs. All 30 full-run and 12 pilot genuine pre-edit
responses were rejected when graded against the edited bytes. The target file
was the first hit in all three workloads before edit/rename/replacement; rename
changed its reported path, deletion removed it (empty for declarations), and
the divergent export shifted its first line by one. The timestamp-preserving
edit changed the cited bytes without changing file size or mtime.

The initial failing control is retained in [initial-failure.json](initial-failure.json):
`python3 -B benchmarks/local-index/paired_resources.py --replay
benchmarks/local-index/resource-trials/stale-response.json` exits **1**, excluding
all four stale pairs. The current public stdio trials exercise the same developer
action—search, edit while preserving timestamp, then search again—and return
current source in every tested arm. These observations strengthen correctness
evidence; this patch does not claim to fix a product freshness bug.

Times below are milliseconds, diagnostics off, four pairs per cell. Each arm
shows median [min, max]; the delta is the median of paired retained-minus-scan
differences, which need not equal the difference of arm medians.

| Workload | Phase | Retained | Scan | Paired delta [range] |
| --- | --- | ---: | ---: | ---: |
| fastapi/lexical | cold | 224.9 [221.4, 229.7] | 225.8 [217.3, 229.2] | -0.2 [-7.8, 10.8] |
| fastapi/lexical | immediate | 305.4 [299.8, 355.7] | 204.7 [198.4, 246.2] | 104.5 [93.6, 109.5] |
| fastapi/lexical | restart | 272.9 [264.3, 285.4] | 211.4 [206.3, 218.1] | 60.7 [51.5, 75.4] |
| fastapi/lexical | edit | 250.4 [242.4, 253.9] | 212.2 [201.2, 232.4] | 39.2 [18.3, 42.6] |
| zustand/lexical | cold | 27.4 [23.7, 30.0] | 28.6 [27.2, 37.5] | -2.9 [-10.6, 2.8] |
| zustand/lexical | immediate | 24.3 [21.7, 26.2] | 17.9 [15.3, 21.4] | 5.0 [3.2, 10.9] |
| zustand/lexical | restart | 30.5 [26.4, 31.5] | 29.9 [29.4, 34.4] | -1.0 [-4.8, 2.1] |
| zustand/lexical | edit | 20.1 [19.2, 22.7] | 17.5 [15.8, 24.0] | 3.5 [-4.3, 4.6] |
| zustand/declarations | cold | 22.9 [21.0, 25.2] | 21.7 [18.8, 24.2] | 1.8 [-2.7, 4.7] |
| zustand/declarations | immediate | 14.2 [12.1, 15.7] | 15.2 [10.8, 17.3] | -1.1 [-5.1, 4.9] |
| zustand/declarations | restart | 20.9 [19.0, 21.7] | 20.9 [19.4, 35.3] | -1.0 [-13.6, 1.5] |
| zustand/declarations | edit | 11.9 [10.1, 13.1] | 13.7 [10.4, 39.5] | -2.0 [-26.8, 0.7] |

The full report also gives all six subsequent phases by mode with the same
paired denominators and summaries. Scan-only saves 93.6–109.5 ms on all four
FastAPI immediate requests, 51.5–75.4 ms on restarts, and 18.3–42.5 ms after edit.
The pilot restart saving was 38.8 ms and its post-edit saving 96.9 ms. This
reproduces a workload-specific performance regression in retaining lexical
records. Zustand immediate lexical requests also favor scan in all four full-run
pairs (3.2–10.9 ms), while restart differences cross zero.

**Lexical default decision: retain the current product implementation and
default for this delivery; use scan-only for this measured FastAPI middleware
workflow.** Confidence is high in the source-equivalence verdict for the tested
cases and moderate in the observed FastAPI scan benefit on this host. A global
default change remains insufficiently supported by these two single-query
workloads: Zustand restart differences change sign, the pilot Zustand restart
favors retained cache by 0.5 ms, and the host is heavily loaded. A change to a
workload-dependent policy would need a workload-selection rule and its own
evidence. The strongest counterexample to keeping the current default is
FastAPI: all four full-run warm and edited pairs favor scan, with roughly three
times the first-process CPU and a long background tail under retained caching.
This counterexample is a reason for targeted scan use and a quieter-host replay,
not evidence that retained lexical caching is faster. No eviction candidate is
adopted; scan-only is the tested fallback.

**Declaration default decision: retain current caching.** Confidence in
correctness is high for the exercised TS workload; confidence in a speed benefit
on this small workload is low. The restarted medians are both 20.9 ms, with
paired differences spanning −13.6 to +1.5 ms. The strongest counterexample is
the retained background tail and CPU cost without a stable foreground gain:
the cold-plus-immediate process consumes 65–72 ms CPU versus 29–35 ms for scan,
and EOF-to-exit takes 22.8–50.1 ms versus 1.4–2.0 ms. The pilot also retains a
126.5 ms cold retained response against 27.2 ms scan; the full run did not
reproduce that magnitude. This does not justify replacing the existing default
across larger TS/JS workloads. Native FastAPI declaration caching cannot be
qualified by this extractor, and is explicitly unsupported.

These decisions preserve the contract's conservative adoption requirement and
leave product policy changes and independent replay with the controller. A
quiet-host replication over varied queries and larger TS/JS workloads could
reverse either global decision.

## Cost attribution and retained growth

In the full run's instrumented FastAPI restart, 1,089 of 1,131 live-read files
reuse lexical records. All **3,937,697 bytes** are still read. Foreground
pre-ranking time is 253.1 ms: discovery 13.9, reads 126.5, content hashing 3.1,
SQLite/checksum/JSON lookup and decoding 97.1, and 12.5 ms unassigned within
pre-ranking. Its scan partner spends 211.2 ms pre-ranking: discovery 11.9, reads
125.4, and 73.9 ms residual including tokenization. This supports cache
lookup/decoding as a material cost, rather than blaming hashing alone. The instrumented request
ends at 254.5 ms, leaving 1.5 ms beyond pre-ranking for ranking, hit reconstruction,
serialization and response transport combined. It does not separate the
database, checksum and decoder costs.

Zustand's instrumented lexical restart reads **262,428 bytes** across 49 files,
reuses 47 and scans two. Its pre-ranking 19.1 ms comprises 3.9 discovery, 6.0
reads, 0.2 hashing, 7.5 lookup/decoding, and 1.6 ms residual. Its scan partner's
pre-ranking interval is 22.3 ms. Thus the same instrumented breakdown provides
a counterexample to a universal lexical scan advantage.

The worker uses independent zero-timeout SQLite writes; overlapped foreground
readers can cause skipped writes. A settled process is not proof of a fully
populated cache. The between-request SQL row-count observer also briefly opens
a read transaction and can interfere with worker writes. The experiment does
not isolate foreground-reader contention from observer contention, so skipped
population cannot be assigned exclusively to normal client activity. Instrumented declaration restart reuses 30/33 files and the
edit reparses one, reusing 32. The main instrumented FastAPI first process
settles at 902 unique content rows and later reaches 946; this increase includes
completion of missed population and new versions. It cannot all be attributed
to stale versions. In particular:

| Instrumented cache | After revert | After deletion | After divergent export | Final payload / SQLite bytes |
| --- | ---: | ---: | ---: | ---: |
| FastAPI lexical | 945 | 945 | 946 | 2,730,931 / 4,231,168 |
| Zustand lexical | 49 | 49 | 50 | 226,388 / 303,104 |
| Zustand declarations | 34 | 34 | 35 | 91,933 / 155,648 |

Revert and deletion do not evict prior content. Rename reuses content identity
while output uses the live path. Sharing a divergent export retains another
version. Scan-only arms leave no database. This short sequence establishes
retention, not a long-term growth rate or an eviction bound. The pending-source
queue is bounded; retained SQLite data is not bounded by that queue limit.

First-process FastAPI CPU (cold plus immediate, through shutdown) is
1.428–1.551 s retained versus 0.445–0.509 s scan. Retained EOF-to-exit is
777–855 ms versus 1.7–2.0 ms scan. Zustand lexical totals are 94–110 ms CPU
versus 40–52 ms, with 31.8–38.8 ms shutdown versus 1.9–3.4 ms. This quantifies
foreground-plus-background cost and the remaining tail, without assigning
all resource use to the worker.

Instrumentation comparisons are too noisy to estimate timer overhead causally.
For the four primary request intervals, the single diagnostics-on FastAPI
retained arm differs from its first off arm by −52.5 to −3.5 ms; scan differs
by −34.4 to +17.1 ms. The corresponding ranges are −6.5 to +2.9 and −8.8 to
+4.3 ms for Zustand lexical, and −3.0 to +2.8 and −1.8 to +1.0 ms for
declarations. The pilot instrumented FastAPI restart alone spent 1,567 ms
pre-ranking, substantially above the full run's 253 ms. Instrumentation state,
cache completeness, run order and scheduling are confounded. There is no
uninstrumented-build control, so compilation of the disabled timers' branch
cannot be assigned an overhead from this evidence.

## Friction and handoff

The host is Intel macOS 13.7.8 with four logical CPUs; the full run begins at
load averages 33.9/48.5/33.5. OS page-cache state and other activity are
uncontrolled. The offline release build took 6m21s in a new private Cargo target.
No release binary existed in this worktree. Existing local pinned corpus
material avoided downloads and remote operations. Indexed code-search tools
were not exposed, so exploration used targeted native reads. Process inspection
with `ps` was denied by the sandbox; the existing claim was inspected read-only
and no competing claim or controller process was created.

The lexical namespace hashes `search.rs`, so adding diagnostic spans invalidates
older lexical cache keys; existing databases can retain the old namespace's
rows. Every measured arm starts in a private empty cache, making that upgrade
effect outside these timings. This patch changes observability, with no cache
policy change and no new dependencies.

The existing claim remains with the controller. Repository commits, remote
state reconciliation, independent review and merge were left to that owner.
Local command results and complete logs are in [checks.json](checks.json).
The full live worktree suite supplements exported-corpus trials with actual
linked Git worktrees and concurrent sessions.

## Verification results

All 12 commands in `checks.json` exit zero. The initial negative replay's exit
one is expected and retained separately. The following commands ran from this
worktree at the pinned base plus the recorded timing overlay, with
`CARGO_TARGET_DIR=/private/tmp/cache-lifecycle-target` and
`ASTROGRAPH_NO_CACHE=1` (fixtures explicitly enable their own private caches):

- `cargo fmt --all -- --check`: pass.
- `cargo test --locked --offline --test cache`: 4 passed; selected index-refresh boundary gate.
- `cargo clippy --locked --offline --all-targets -- -D warnings`: pass.
- `cargo build --locked --offline`: pass.
- `cargo test --locked --offline`: 32 passed across unit, cache and CLI tests.
- `python3 -X utf8 rust/tests/worktrees.py /private/tmp/cache-lifecycle-target/debug/astrograph -v`: 15 passed, one skipped. Includes concurrent linked worktrees, timestamp-preserving edits, containment, ordering, source bytes, partial coverage and response budget. The byte-filename fixture is unsupported on this filesystem; observed case sensitivity is `distinct=false` in both checkouts.
- `python3 -B benchmarks/selected_stdio.py /private/tmp/cache-lifecycle-target/release/astrograph`: scan and persistent selected-source freshness passed.
- `python3 -B rust/tests/native_stdio.py /private/tmp/cache-lifecycle-target/release/astrograph`: 31 frozen stdio observations matched; native scenario passed.
- `python3 -B -m unittest discover -s benchmarks/local-index/lifecycle -p test_study.py -v`: 2 tests passed, including Unicode/CRLF byte-shift and stale controls, and rejection of missing, duplicate, failed, ungraded, wrong-source and NaN evidence rows.
- `python3 -B benchmarks/local-index/lifecycle/study.py replay benchmarks/local-index/lifecycle/observations.json`: pass; complete roster and recomputed paired summaries.
- The same replay command with `pilot.json`: pass.
- `git diff --check`: pass.

The release binary and current source overlay were also checked against the
report's SHA-256 values, and all changed/untracked paths were checked against
the contract's write roots. Existing tests and frozen acceptance were preserved.
The controller's clean-revision gate and independent review remain with the
controller because this delivery intentionally creates no commit.
