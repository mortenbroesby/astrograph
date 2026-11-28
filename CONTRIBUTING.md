# Contributing to Astrograph

Use the [roadmap](specs/roadmap.md) to find the milestone and the [engineering workflow](AGENTS.md) to identify its acceptance criteria and review boundaries.

Install rustup and run `cargo run --locked -- --version` from the repository root. Cargo uses the compiler, rustfmt and Clippy pinned in [rust-toolchain.toml](rust-toolchain.toml). The manifest declares the minimum supported Rust version. When changing the compiler baseline, verify both settings against a clean build.

Run the [four Rust checks](README.md#rust-development) before pushing. The local command `cargo lint` runs the same locked Clippy invocation as CI. Test CLI behavior through the executable, including its exit status. Keep fixture bytes intact when testing source ranges or line endings.

Open a draft PR with the exact commit, the behavior exercised, and any checks that failed or could not run. Changes to CI and acceptance tests receive separate review under the engineering workflow.
