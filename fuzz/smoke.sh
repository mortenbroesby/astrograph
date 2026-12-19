#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cargo +nightly-2026-01-15 metadata --manifest-path fuzz/Cargo.toml --locked --format-version 1 > /dev/null
for target in config range; do
  cp -R "fuzz/corpus/$target" "$tmp/$target"
  cargo +nightly-2026-01-15 fuzz run "$target" "$tmp/$target" -- -runs=1000 -seed=947 -max_len=8200 -timeout=5
done
