# Reproducing the paired macOS release measurements

These trials exercise the public stdio retrieval server on the labelled Zustand declaration workload. Each release receives the same two queries, restart and timestamp-preserving edit. See the [runner documentation](../README.md) for the measurement boundaries.

## Build the two binaries

Run from the Astrograph repository on macOS. The commands use Cargo's release profile and each revision's committed lockfile. The recorded machine had the dependencies in its Cargo cache. A new machine can run `cargo +1.90.0 fetch --locked` inside each exported tree before building offline.

```sh
export pair_dir="$(mktemp -d)"
export baseline=1c26f55333f4a48c577acc233ab2dc65c2cb0a64
export candidate=0959554b15cbbe97bc32b2b9633b3290953e0393
for revision in "$baseline" "$candidate"; do
  mkdir "$pair_dir/$revision"
  git archive "$revision" | tar -x -C "$pair_dir/$revision"
  (cd "$pair_dir/$revision" && CARGO_BUILD_JOBS=1 cargo +1.90.0 build --offline --locked --release --bin astrograph) || exit 1
  cp "$pair_dir/$revision/target/release/astrograph" "$pair_dir/astrograph-$revision"
done

git clone https://github.com/pmndrs/zustand.git "$pair_dir/zustand"
git -C "$pair_dir/zustand" cat-file -e '0ea8be27db13019819fc1c0492e5b672dd7b6f4b^{commit}'
```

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
