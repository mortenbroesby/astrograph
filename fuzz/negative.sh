#!/usr/bin/env bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/src/source_range" "$tmp/src/local_import"
mkdir -p "$tmp/fuzz"
cp "$root/fuzz/Cargo.toml" "$root/fuzz/Cargo.lock" "$root/fuzz/rust-toolchain.toml" "$tmp/fuzz/"
cp -R "$root/fuzz/fuzz_targets" "$tmp/fuzz/"
cp "$root/src/source_range/selection.rs" "$tmp/src/source_range/selection.rs"
cp "$root/src/local_import/config.rs" "$tmp/src/local_import/config.rs"
python3 - "$tmp/src/source_range/selection.rs" <<'PY'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
s = p.read_text()
old = 'Ok((start, end))'
assert s.count(old) == 1
p.write_text(s.replace(old, 'Ok((start, end - 1))'))
PY
cat > "$tmp/Cargo.toml" <<'MANIFEST'
[package]
name = "fuzz-replay-root"
version = "0.0.0"
edition = "2024"
MANIFEST
printf 'fn main() {}\n' > "$tmp/src/main.rs"
cd "$tmp"
export CARGO_TARGET_DIR="$root/fuzz/target-negative"
cargo +nightly-2026-01-15 fuzz build range
set +e
cargo +nightly-2026-01-15 fuzz run range "$root/fuzz/corpus/range/unicode" -- -runs=1 > "$tmp/failure.log" 2>&1
status=$?
set -e
cat "$tmp/failure.log"
test "$status" -ne 0
grep -F 'byte coordinate mismatch' "$tmp/failure.log"
cp "$root/src/source_range/selection.rs" "$tmp/src/source_range/selection.rs"
cargo +nightly-2026-01-15 fuzz run range "$root/fuzz/corpus/range/unicode" -- -runs=1
printf 'shifted endpoint rejected; identical Unicode input passed unchanged\n'
