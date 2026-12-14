#!/usr/bin/env bash
set -euo pipefail

: "${BASE:?BASE is required}" "${CANDIDATE:?CANDIDATE is required}" "${GITHUB_OUTPUT:?GITHUB_OUTPUT is required}"
test "$(git rev-parse HEAD)" = "$CANDIDATE"
base="$(git merge-base "$BASE" "$CANDIDATE")"
changed="$(git diff --name-only "$base" "$CANDIDATE" -- \
  Cargo.toml Cargo.lock rust-toolchain.toml .cargo \
  .github/workflows/engineering.yml src/declarations.rs src/declarations \
  src/file_outline.rs src/index.rs src/search.rs src/source_range.rs src/walker.rs \
  src/direct_cli.rs src/mcp.rs src/main.rs src/tools.json src/response.rs \
  rust/tests/stdio_contract.py rust/tests/native_cli.py \
  rust/tests/declaration_migration_evidence.py rust/tests/installed_declarations.py tests/test_file_outline.py \
  tests/test_rust_declarations.py tests/test_zig_declarations.py \
  engineering/native_evidence_scope.sh tests/test_native_evidence_scope.py benchmarks/mcp_client.py \
  benchmarks/selected_stdio.py benchmarks/selected_source.py benchmarks/rmcp-trial/native-contract.json \
  openspec/changes/share-symbol-declaration-extraction/cases.json)"
printf '%s\n' "$changed"
if [[ -n "$changed" ]]; then
  echo 'run_native=true' >> "$GITHUB_OUTPUT"
else
  echo 'run_native=false' >> "$GITHUB_OUTPUT"
fi
