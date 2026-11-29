## Context

The six routes in benchmarks/harness.py dispatch to existing scripts. Subsequent PRs landed reusable offline operations in both script and module form. The resource runner now emits schema v2 and continues to replay v1.

## Decisions

Extend the current catalogue without duplicating scorers or converting individual studies to a new result schema. Preserve direct execution and the six existing routes. Support normal package imports for module-based tools and preserve the calling directory when handling a user's relative input paths. Report per-route prerequisites, including the exact optional tokenizer. A catalogue or help command must work with only standard Python.

## Verification

From outside the checkout, run the common command by absolute path and compare its status and output with each direct entrypoint, including a relative input filename containing spaces. Verify the cross-study JSON and Markdown, a deliberately invalid source input and a missing or incorrect tokenizer. Match direct stdout for valid inputs and produce a failing status for invalid input. No call may launch a client or fetch corpus data by default. Keep elapsed time and provider usage outside this contract.
