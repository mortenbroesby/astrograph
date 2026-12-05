## 1. Find an exact declaration in the active checkout

- [x] 1.1 Freeze a source oracle for an exact name in `[id].ts`, the competing name in `i.ts`, a text-only mention, a missing name and multiple valid declarations in one file. Observe the current result through both public adapters.
- [x] 1.2 Reuse the current declaration extractor and source-access constraints. Expose a literal path plus name in the CLI and MCP with exact source and explicit ambiguity, coverage and budget behavior.
- [x] 1.3 Repeat in original and independently edited linked worktrees with an inserted line and a rename. Reject offset, filename and stale-source counterexamples.
- [x] 1.4 Run independent verification and hosted CI. Record the supported parser scope and merge receipt in the epic. Use the next reference or dependency task to establish whether declaration identity supports a complete cross-file investigation.

[Implementation and independent review](https://github.com/mortenbroesby/astrograph/pull/489) · [Hosted verification](https://github.com/mortenbroesby/astrograph/actions/runs/47582856008)
