# Astrograph

Astrograph aims to help Codex and GitHub Copilot answer questions about a local checkout with a small amount of verifiable source. An agent should be able to start with a symptom, discover which code owns the behavior, follow it across files, and cite the lines that settle the question.

The Rust reimplementation is in design. Its first deliverable is a benchmark of how agents answer these questions today. The first executable milestone is exact TypeScript lookup through both clients. Later milestones earn their place by improving answer quality or reducing the total cost of reaching a correct answer.

[Read the design and roadmap](specs/README.md) · [Original TypeScript implementation](https://github.com/mortenbroesby/astrograph/tree/2da8774)

Developers can start with [the engineering workflow](AGENTS.md) and its [design and evidence](engineering/DESIGN.md).

## Try refactor discovery locally

Build with `cargo build --locked --release` and put ripgrep (`rg`) on your PATH.
Start a local stdio MCP server by configuring your client to run the absolute
path to `target/release/astrograph` with the arguments `serve --root` followed
by the absolute path of the worktree you want to search. No target repository
configuration or generated index is required. The experimental `search_code`
tool ranks small source excerpts and returns file paths and line numbers.
See the [Nemlig trial](benchmarks/nemlig-refactor/README.md) for the question,
client configuration and scoring criteria.

## Rust development

Install rustup, then run `cargo run --locked -- --version` from the repository
root to build the CLI and print its version. Rustup reads the toolchain and
component versions from `rust-toolchain.toml`.

Run the same checks as CI with the following commands.

```sh
cargo fmt --all -- --check
cargo clippy --locked --all-targets -- -D warnings
cargo build --locked
cargo test --locked
```

See [Contributing](CONTRIBUTING.md) for toolchain and review conventions, [Security](SECURITY.md) for reporting concerns, and [LICENSE](LICENSE) for Astrograph’s MIT license.
