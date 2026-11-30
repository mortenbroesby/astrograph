# Rust development

Choose a focused boundary test using the [Rust verification guide](rust-verification.md).

Install rustup, then run `cargo run --locked -- --version` from the repository
root to build the CLI and print its version. Rustup reads the toolchain and
component versions from `rust-toolchain.toml`.

The installed `astrograph serve --root ABS` command uses the official Rust MCP SDK
over stdio. Clients should send a complete `initialize` request with client
information and capabilities, wait for the response, and then send
`notifications/initialized` before listing or calling tools. The SDK skips
malformed JSON lines. A subsequent valid request on the same connection can
still succeed. Python probes can reuse [the repository handshake](../benchmarks/mcp_client.py).

Run the core Rust and worktree checks from the repository root.

```sh
cargo fmt --all -- --check
cargo clippy --locked --all-targets -- -D warnings
cargo build --locked
cargo test --locked
python3 -X utf8 rust/tests/worktrees.py target/debug/astrograph -v
```

To replay the macOS release checks for source retrieval, build the shipped profile and run the same fixtures against that executable:

```sh
cargo build --locked --release
python3 rust/tests/native_stdio.py target/release/astrograph
python3 -X utf8 rust/tests/worktrees.py target/release/astrograph -v
python3 -X utf8 benchmarks/selected_stdio.py target/release/astrograph
```

In the worktree test output, compare the two `long-path` records across Apple Silicon, Intel macOS and Linux. For each checkout compare its source digest, byte offsets, coverage and serialized size against its budget. The `case volume` lines report the filesystem behavior actually observed. The byte-filename test reports a skip when the volume cannot create its fixture. The selected-source replay checks that edits invalidate earlier selections.

See [Contributing](../CONTRIBUTING.md) for toolchain and review conventions, [Security](../SECURITY.md) for reporting concerns, and [LICENSE](../LICENSE) for Astrograph’s MIT license.

## Verify the npm package

[Staging run 46295640492](https://github.com/mortenbroesby/astrograph/actions/runs/46295640492)
packed the reviewed Apple Silicon and Intel executables with
`python3 -B packaging/npm/stage.py ARM64_BINARY INTEL_BINARY packed`.
Each native Mac ran `python3 -B rust/tests/npm_install.py packed/astrograph-2.0.0.tgz HOST`
with its own host (`arm64` or `x64`). Both installed identical bytes, exercised
stdio and tested upgrade and rollback against a synthetic 1.0.0 package.
The same command with `linux` verified npm rejected the package on Ubuntu.

[Final staging checks](https://github.com/mortenbroesby/astrograph/actions/runs/46300394698) · [Public release verification](https://github.com/mortenbroesby/astrograph/actions/runs/46301410484) · [Release procedure](../release/README.md)
