## 1. Bind the native exchange

- [x] 1.1 Exercise the built-in transport in the existing disposable offer preflight and validate the initial and follow-up metadata, full wire requests, native events, runtime and actual tool results.
- [x] 1.2 Preserve the #695, #699 and #703 historical outcomes. Test missing and changed attribution, extra context or skills, wrong checkout, wrong tool schema, altered call metadata and delivery, mismatched provider, reordered arms and reused evidence.

## 2. Verify independently

- [x] 2.1 Have an independent reviewer check the reference conditions, all arm receipts and chronology before freezing. Capture a fresh validating set in the same order with matching pins. Retain any invalid attempts.
- [x] 2.2 Publish sanitized pins, replay commands and per-arm observations or a reproducible stop. Challenge a changed attribution with the corresponding wire and trace both changed. Repeat read-only after integration. Leave live parity, adoption, grading and cost unclaimed.

[PR #713](https://github.com/mortenbroesby/astrograph/pull/713) integrated at `2aad026f07cf341e5451b2cd20e9e04f3d87d0bb`. The [read-only replay](../../../benchmarks/workspace-repair/agent-offers/README.md#built-in-provider-and-tool-delivery) on that merge reproduced the published result byte for byte, rejected both the changed attribution and overlapping tool calls, and preserved the original pilot stop. The reference and validation describe the pinned executable from before #722. No new authenticated requests or scored repairs were made.
