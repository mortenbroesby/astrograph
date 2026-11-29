# Reproducing the paired macOS release measurements

These trials exercise the public stdio retrieval server on the labelled Zustand declaration workload. Each release receives the same two queries, restart and timestamp-preserving edit.

## Measurement boundaries

Each arm uses an isolated source export and an empty private cache that persists across its two server processes. Cold and restart intervals begin immediately before process creation. Spawn times end when the local process and pipes are ready. Follow-up and post-edit intervals start before sending the request. Receipt ends at the complete response line. Eligibility requires current source bytes, coordinates, ordered hits and coverage to match the grader. The separate graded interval also includes parsing, source reads and grading. Shutdown runs from EOF through observed process exit. The edit takes place outside the request interval.

The runner obtains user/system CPU time and peak RSS when it reaps the server PID with wait4. CPU is in seconds. Darwin provides RSS in bytes and Linux provides KiB, converted to bytes. Descendant costs are not separately attributable. Both collector states poll for exit at the same 1 ms interval. Raw records include load averages before and after each condition. Missing counters carry a reason. The two server invocations have distinct process totals.

Replay with `python3 -B benchmarks/local-index/paired_resources.py --replay REPORT.json`. It checks the roster, inputs, oracle fingerprints, units, durations and paired summaries. Exit zero indicates every pair passed, one indicates a recorded failure, and two indicates invalid evidence. Run deterministic tests with `python3 -B -m unittest discover -s tests -p test_paired_resources.py`.

## Build the two binaries

Run from the Astrograph repository on macOS. The commands use Cargo's release profile and each revision's committed lockfile. The recorded machine had the dependencies in its Cargo cache. A new machine can run `cargo +1.90.0 fetch --locked` inside each exported tree before building offline.

```sh
export pair_dir="$(mktemp -d)"
export baseline=1c26f55333f4a48c577acc233ab2dc65c2cb0a64
export candidate=0959554b15cbbe97bc32b2b9633b3290953e0393
for revision in "$baseline" "$candidate"; do
  mkdir "$pair_dir/$revision"
  git archive "$revision" | tar -x -C "$pair_dir/$revision"
  (cd "$pair_dir/$revision" && CARGO_TARGET_DIR="$pair_dir/$revision/target" CARGO_BUILD_JOBS=1 cargo +1.90.0 build --offline --locked --release --bin astrograph) || exit 1
  cp "$pair_dir/$revision/target/release/astrograph" "$pair_dir/astrograph-$revision"
done

git clone https://github.com/pmndrs/zustand.git "$pair_dir/zustand"
git -C "$pair_dir/zustand" cat-file -e '0ea8be27db13019819fc1c0492e5b672dd7b6f4b^{commit}'
```

The recorded run initially shared a Cargo target directory to reuse third-party dependencies. Cargo reported the Astrograph binary as fresh for the second revision and returned the baseline bytes. The provenance check rejected that candidate before any measurement. Cleaning the Astrograph package in the temporary release target and rebuilding produced a fresh compiler artifact. The commands above give each revision its own target directory to avoid the collision.

## Run the comparisons

Supply a description of concurrent work, power conditions and other known load on the measurement host. The runner exports the pinned corpus object for each condition.

```sh
runner=benchmarks/local-index/paired_resources.py
flags='cargo +1.90.0 build --release --locked --offline --bin astrograph; CARGO_BUILD_JOBS=1'
python3 -B "$runner" "$pair_dir/astrograph-$baseline" "$pair_dir/astrograph-$candidate" "$pair_dir/zustand" declarations \
  --baseline-revision "$baseline" --candidate-revision "$candidate" --build-flags "$flags" \
  --host-activity "$host_activity" --repeat 4 >comparison.json
python3 -B "$runner" "$pair_dir/astrograph-$candidate" "$pair_dir/astrograph-$candidate" "$pair_dir/zustand" declarations \
  --baseline-revision "$candidate" --candidate-revision "$candidate" --build-flags "$flags" \
  --host-activity "$host_activity" --repeat 4 --control >collector-control.json
```

## Challenge the freshness verdict

The checked-in [negative control](../controls/replay_pre_edit.py) forwards public requests to the supplied release. On the post-edit query it skips the search and immediately replays the genuine pre-edit result. The expected exit status is one. Inspect the failed candidate stage, its reason and the excluded pair numbers.

```sh
ASTROGRAPH_REFERENCE_RELEASE="$pair_dir/astrograph-$candidate" python3 -B "$runner" \
  "$pair_dir/astrograph-$candidate" benchmarks/local-index/controls/replay_pre_edit.py "$pair_dir/zustand" declarations \
  --baseline-revision "$candidate" --candidate-revision "$candidate" --build-flags "$flags plus the stale replay control on candidate" \
  --host-activity "$host_activity" --repeat 4 >stale-response.json
```

## Intel macOS results

Four release pairs produced 32 graded declaration responses. All matched the frozen scan oracle. The table gives the median and range of **within-pair** candidate-minus-baseline receipt times, in milliseconds. The one-minute load average was 25.4–28.1 on a four-logical-CPU host. [Release pairs](comparison.json) · [Build identities](builds.json)

| Boundary | Median delta (ms) | Range (ms) |
| --- | ---: | ---: |
| Launch to first eligible evidence | +142.8 | −2065.6 to +250.9 |
| Different query in same process | −30.0 | −184.4 to +403.7 |
| Restart with populated cache | +3.2 | −2.9 to +20.1 |
| First query after edit | +11.1 | −84.7 to +14.9 |
| Shutdown after cold and live queries | −0.6 | −4.2 to +10.5 |
| Shutdown after restart and edit | −0.1 | −4.6 to +0.4 |

Median user/system CPU times for the first server invocation were 0.331/0.071 seconds for baseline and 0.324/0.071 for candidate. Median peak RSS was 11,491,328 and 11,337,728 bytes respectively. After restart the corresponding CPU times were 0.018/0.023 and 0.019/0.026 seconds, and median peak RSS was 4,708,352 and 4,796,416 bytes. Each process serves two queries. Its resource totals include shutdown.

All 32 responses in the separate identical-release control also passed. Enabling collection produced a median cold difference of +7.8 ms (range −596.6 to +85.3) and a median live follow-up difference of −292.5 ms (range −332.7 to −178.8). That apparent follow-up gain between identical binaries exceeds the release comparison. Collector overhead and the direction of any release speed change remain unresolved under these conditions. [Collector control](collector-control.json)

The stale-response control returned all four edited responses in 0.24–0.63 ms, faster than their genuinely refreshed partners (30–352 ms). The grader rejected all four as wrong citations. Offline replay returned one and listed pairs 1–4 as excluded. Two separate offline replays of each of the three reports produced identical summaries and exit codes. [Stale-response pairs](stale-response.json)

An independent reviewer repeated the lexical workflow on the same corpus. A valid pair passed. A proxy shifting a byte coordinate after the edit failed with the three prior stage grades retained. The independent review binary's SHA-256 subsequently matched the freshly rebuilt candidate. [Independent observations](independent-coordinate-control.json)

**Next experiment under #238.** Break down the cold process and its different-query follow-up into foreground source reads, parsing and index reuse. Collect work counts alongside separate monotonic intervals. Test both binaries on the same pinned inputs and repeat the identical-binary control on a quieter Mac. The present external timings cannot distinguish repeated work from scheduler contention. Agent answer latency, provider tokens and adoption still require separate native-agent trials.
