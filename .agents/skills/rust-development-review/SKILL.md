---
name: rust-development-review
description: Guide Rust ownership, error, boundary, dependency, and performance decisions.
---

- Start with a real caller. Identify the value or error it needs and how long the data must live. Borrow within a call and own retained data. Explain the ownership before adding a clone or shared state.
- Keep parsing, output, and exit codes at the CLI boundary. Share typed retrieval results across CLI and MCP. Trace success, empty results, and errors through the public adapter. Add operation and path to recoverable errors. Reserve `expect` for invariants and document public errors and panics.
- Enforce input limits while reading. Test exact and excessive sizes. For framed streams, test whether the next frame remains readable. Use standard I/O traits to inject elusive failures and a built-binary test to check wiring.
- Trace untrusted paths and sizes through validation. Prefer safe Rust. Isolate unsafe operations and document their invariants. Test cancellation, shutdown, and partial publication when workers or caches change.
- Check an existing caller before changing an API. Prefer existing types and dependencies. For a new crate, check features, licence, maintenance, advisories, lockfile and minimum Rust version. Explain the decisive tradeoff.
- Profile before optimizing. Pin revision, corpus, queries, build profile and machine. Repeat both runs and compare paths, order and exact excerpts.
- Fix Clippy findings at their source. Use a narrowly scoped `#[expect(..., reason = "...")]` for justified exceptions.
- Exercise the smallest failing case through the normal caller and run the [Rust checks](../../../docs/development.md). For CLI behavior check output and exit status. As verifier, derive expectations independently and record the exact revision, assertion and remaining uncertainty. Choose a boundary check from the [verification guide](../../../docs/rust-verification.md).
