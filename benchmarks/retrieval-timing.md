# Local search timing

Build with the pinned Rust toolchain and keep ripgrep on PATH. From the Astrograph checkout run:

```sh
cargo bench --locked --bench retrieval -- --sample-size 10 --warm-up-time 1 --measurement-time 2
```

Both measurements send the same stdio search request against the checked-in [tiny fixture](corpora/tiny/price.ts). The oracle checks its exact source bytes, relative path, inclusive line range, half-open byte range and complete coverage. Each measured response must equal the validated response. The elapsed interval ends when the response line arrives. It excludes checking the response and shutting down the child.

- `tiny/live-server-search` starts the process before measurement and reuses it. Every query still enumerates files with rg and scans the source.
- `tiny/process-start-and-search` starts a new process per sample iteration. It includes launch, pipe setup and the first search. Filesystem caches are uncontrolled and may be warm. It sends a tool call directly and excludes MCP client negotiation and model time.

Criterion runs in the bench profile. Its default features are disabled. It is a development dependency and does not enter the release CLI's normal dependency graph. The sample size above is for a smoke baseline. Retain raw estimates under `target/criterion` when comparing revisions on the same machine. Repeat candidate and baseline in alternating order and include larger, pinned inputs before attributing an improvement.

## First smoke run

Intel Core i5-7360U, macOS 13.7.8, Rust 1.90.0, ripgrep 15.2.0, Criterion 0.8.2. Benchmark and server sources match commit `b7f62973`. Fixture Git blob `932c89ce9e0937237bc169dbad9ed92992338809`. The command above used ten samples per boundary on a shared development laptop, with other builds running during the session.

| Boundary | Criterion point estimate | Reported interval |
| --- | ---: | ---: |
| Existing server, complete search | 43.776 ms | 37.371–52.410 ms |
| Fresh process through first search response | 42.270 ms | 40.558–45.876 ms |

Both returned the same verified 112-byte excerpt. The intervals overlap. These observations establish that the benchmark runs end to end; estimating startup cost or a change in retrieval performance requires repeated comparable trials.
