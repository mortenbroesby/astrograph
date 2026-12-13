## 1. Authenticate the provider transition

- [x] 1.1 Replay the exact retained shell trace and original rejection. Verify every added field and compare the entire remaining envelope.
- [x] 1.2 Reject independent changes to attribution, turn, timestamp, content kind, unknown fields, checkout, revision, dirty state, skills, text, tool schema, permissions, model and budget.

## 2. Test the four offers without inference

- [x] 2.1 Capture fresh, isolated credential-free first requests for shell, MCP, CLI and prepared jCodeMunch. Retain wire and native evidence and all failed attempts.
- [x] 2.2 Publish a sanitized field comparison and replay it read-only with a wrong-checkout challenge. Keep unsupported arms blocked. Leave all scored slots closed.

[PR #703](https://github.com/mortenbroesby/astrograph/pull/703) merged at `de232dd8`. [The four local offers](../../../../benchmarks/workspace-repair/agent-offers/README.md) verified the checkout and annotations. Only the retained live shell request establishes attribution. The remaining treatments still need independent provider evidence before a new comparison. No scored slots reopened.

At `ff346cfc` the read-only replay matched the retained comparison byte for byte, rejected the wrong checkout and reproduced the original stop with three undispatched slots. All 45 focused checks passed.
