## 1. Open a symbol from a file outline

- [x] 1.1 Freeze the two pinned source oracles and reproduce the known-path unknown-symbol gap using the current public tools.
- [x] 1.2 Implement one source-ordered file outline through CLI and MCP for named top-level functions and classes and named direct class methods in JS/TS and Python.
- [x] 1.3 Follow the Frontend Lab and FastAPI outline rows to exact current source. Reject a swapped same-name method owner and verify an edit on one linked worktree leaves the other outline correct.
- [x] 1.4 Verify exact path handling, input eligibility, unsupported and invalid syntax, and partial result and byte limits. Confirm the installed Codex launcher discovers the operation and follows a row into an exact range.
- [x] 1.5 Pass public regressions, hosted CI and independent source verification on the submitted commit. Replay the merged product path and record the coverage in the competitive inventory.

The clean merged-tree replay at `8252228a94b6b3ae70bd401d1eefaac7ee173dbf` matched both Frontend Lab declarations and all 20 FastAPI declarations. The CLI and MCP agreed on the outlines and on exact source reads for the functions and methods. The edited FastAPI checkout moved the selected method from line 128 to 129 while its linked original stayed intact. The verifier reproduced the swapped-owner rejection and the shifted-endpoint binary failure. Installed Codex discovered the outline and opened its selected source. Exact-head Linux CI passed 342 product tests. [Merged implementation](https://github.com/mortenbroesby/astrograph/pull/506) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47602781137)

The short and large outlines measured 531 and 3,848 MCP bytes, with whole-prefix truncation below the byte cap. Review corrections covered mixed-case filenames, transparent wrappers around callable bindings and limiting allocations before rendering. These observations establish source accuracy and bounds for the tested requests. Navigation efficiency remains in the existing qualification queue.

The local macOS gate skipped one non-UTF-8 pathname case. A local watchdog fixture failed during the full run and passed in isolation. The exact-head Linux gate passed with zero skips.
