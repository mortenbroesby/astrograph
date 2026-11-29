## Why

The directed ripgrep and SigMap replay shows which labels were recovered after the full journey. It cannot tell a developer which labels fit within a portable retrieval budget or when a follow-up returned evidence already available.

## What Changes

Replay the original directed comparator payloads and show the cumulative portable retrieval tokens and distinct source labels recovered at fixed budgets. Keep successful and failed captures available separately.

## Capabilities

- New capability: comparator-evidence-budget

## Impact

Offline benchmark code and evidence only. Reuse the authenticated source spans and the existing pinned tokenizer.
