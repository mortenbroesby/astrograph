## 1. Production adapter

- [x] Replace the production protocol adapter with rmcp.
- [x] Check the frozen compatibility contract, including schema and error cases, and run direct CLI and lifecycle tests.
- [x] Verify installed-package retrieval and measure the universal npm archive.
- [x] Exercise the three-tool journey with Codex and Copilot and record remaining verification gaps.

## Compatibility evidence

- The installed Intel package passed all 31 observations in the frozen stdio contract. The previous SDK prototype fails on four of those observations. The package also passed direct CLI retrieval and install, upgrade and downgrade checks.
- The universal npm archive is 7,184,849 compressed bytes and 21,904,051 unpacked bytes. Its SHA-256 is `3b1bbc0a89d386f2db82af7931fbd621d3d6c59222b53c78e6755e31389c5424`. The [native Apple Silicon job](https://github.com/mortenbroesby/astrograph/actions/runs/46501627403/job/142140866197) exercised the same production source and locked dependencies.
- Codex CLI 0.162.1 searched for the generated fixture declaration, read the returned handle, followed the aliased import and reported the literal `cedar` from the installed package.
- Copilot CLI 1.0.117 used its local provider with Qwen3-1.7B. Across three directed turns in one ACP session, Copilot searched, passed the handle it received to `read_selected`, and resolved the alias to `lib.ts:1`. It quoted `return 'cedar'` after the read, then mislabeled the function name as the literal in its import answer. After device sign-in, a single prompt using GitHub-hosted inference completed all three calls in order, reused the issued handle, read current source, resolved the import and returned `cedar`. [PR evidence and integration status](https://github.com/mortenbroesby/astrograph/pull/356)

Run `cargo test --locked` for CLI and I/O error coverage, and `python3 -B rust/tests/stdio_contract.py PATH_TO_BINARY` to compare a built or installed server with the pinned protocol result. The failed-write regression verifies that a declaration search whose reply never reaches the client does not populate the cache.
