# Replaying the typed stdio trial

Run from the Astrograph root with the repository Rust toolchain. Both executables compile the same seven retrieval and response modules. The stand-alone trial package has a separate lockfile.

```sh
cargo build --locked --release
cargo build --locked --release --manifest-path benchmarks/rmcp-trial/Cargo.toml --target-dir target
trial=benchmarks/rmcp-trial
native=target/release/astrograph
sdk=target/release/astrograph-rmcp-trial
python3 -B "$trial/compare.py" "$native" "$sdk" --verify-trial --output comparison.json
python3 -B "$trial/lifecycle.py" "$native" "$sdk"
python3 -B "$trial/resources.py" "$native" "$sdk"
```

On Windows, append `.exe` to the binary paths. The resource sampler uses Unix `wait4`. It discards one launch per binary, alternates the launch order over ten measured rounds, and reports each child's maximum resident set size and the elapsed time from launch through the initialize reply. It measures a fresh process with a warm filesystem cache. The release sizes are unstripped. Each comparison uses two original TypeScript files created under a temporary checkout.

For real client runs, use an authenticated Codex CLI and GitHub Copilot CLI on the shell PATH. Each invocation uses a fresh temporary checkout and a new receipt file. The relay records JSON-RPC methods, tool names, IDs, protocol versions and response field names. The CLI receives a prompt asking it to use all three tools to find the string literal in the generated fixture.

```sh
for client in codex copilot; do
  python3 -B "$trial/clients.py" "$client" "$native" "native-$client.jsonl"
  python3 -B "$trial/clients.py" "$client" "$sdk" "sdk-$client.jsonl"
done
```

The [decision report](../../specs/architecture/rmcp-trial.md) records the versions, outcomes and limitations.
