## Context

On main at 8417eca5 the same synthetic JSONL usage event survives a missing answer on exit 0 but disappears on exit 1 or timeout. native_trial.py returns before parsing the event stream. A zero-cost interpretation would bias cost per grounded success downwards. [Reproduction on #225](https://github.com/mortenbroesby/astrograph/issues/225)

## Goals / Non-Goals

Extend the current client runner and the versioned historical replay format. Keep scorer inputs and historical evidence frozen. These contracts measure a native Codex journey on macOS. Product optimization, Windows process validation, comparator studies and additional providers have separate owners or follow-ups.

## Decisions

Use native_trial.py for process startup, its existing timeout and answer extraction. Record invocation settings, client version, task/corpus identity and model when observable. Measure wall time with a monotonic clock, documenting version-probe and scoring boundaries separately. Retain an attempt even when launch, parsing or scoring fails. A process that exits normally with a wrong answer can have complete billable usage. A terminated process may expose a useful lower bound. Record both observation and completeness so a group with partial data cannot produce a complete token rate.

For Codex CLI 0.162.1 the JSONL writer reads the latest thread usage total. Keep the final confirmed cumulative observation and raw snapshots. Record cached input and reasoning output as subsets when justified by that version. The writer can synthesize an all-zero object when no usage notification exists, so its presence alone cannot establish measured zero. Pin the live executable identity and verify source or documented semantics for that version before applying a normalization. Use null for costs without applicable pinned prices. [Codex JSONL writer at 092d3acd](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/exec/src/event_processor_with_jsonl_output.rs#L118-L129) · [Completion and default usage](https://github.com/openai/codex/blob/092d3acd6bec3e3a14bdc7e7a2810ab628ab759d/codex-rs/exec/src/event_processor_with_jsonl_output.rs#L509-L536)

For portable measurement, first establish which supported local client artifacts contain the exact content supplied to the model, including truncation. A terminal log, server-side response or reconstructed JSON can differ. Link each observed component to its source and encoding. Expose missing categories and avoid inventing tool schemas, round boundaries or a full context total. Reuse tiktoken 0.14.0 and named encodings from the existing [token study](../../../../benchmarks/token-savings/README.md). Report per-component counts and an explicit aggregation boundary. A sum over individual component encodings and tokenization of a complete serialized message can differ.

## Risks / Trade-offs

Retained content can contain private source, paths or secrets. Make raw retention explicit, outside the checkout, private to the user, with cleanup instructions. Default capture can measure in temporary storage. Publish a field-allowlisted summary with hashes, counts and verdicts. Validate redaction with synthetic sentinels, including malformed input and diagnostics. Avoid publishing raw requests or replies.

## Migration Plan

First integrate process capture and a live smoke with the historical format. Independently review correctness and CI on that candidate. Then implement portable offline replay from captured content and publish coverage for one real journey. If a client surface omits components, publish the limitation and propose the smallest supported capture improvement under #225.
