# Local search timing

Build with the pinned Rust toolchain and keep ripgrep on PATH. From the Astrograph checkout run:

```sh
cargo bench --locked --bench retrieval -- --sample-size 10 --warm-up-time 1 --measurement-time 2
```

Both measurements send the same stdio search request against the checked-in [tiny fixture](corpora/tiny/price.ts). The oracle checks its exact source bytes, relative path, inclusive line range, half-open byte range and complete coverage. Each measured response must equal the validated response. The elapsed interval ends when the response line arrives. It excludes checking the response and shutting down the child.

- `tiny/live-server-search` starts the process before measurement and reuses it. Every query still enumerates files with rg and scans the source.
- `tiny/process-start-and-search` starts a new process per sample iteration. It includes launch, pipe setup and the first search. Filesystem caches are uncontrolled and may be warm. It sends a tool call directly and excludes MCP client negotiation and model time.

Criterion runs in the bench profile. Its default features are disabled. It is a development dependency and does not enter the release CLI's normal dependency graph. The sample size above is for a smoke baseline. Retain raw estimates under `target/criterion` when comparing revisions on the same machine. Repeat candidate and baseline in alternating order and include larger, pinned inputs before attributing an improvement.
