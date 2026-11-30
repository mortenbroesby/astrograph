## Context

The earlier paired evaluation used rmcp 3.12.0 on Rust 1.90. Its generated schema, argument decoding and error mapping differed on four observations. See the [archived evaluation](../../../../specs/architecture/rmcp-trial.md).

## Goals / Non-Goals

Delegate stdio and MCP dispatch to the upstream SDK and keep retrieval behavior testable through the product entry point.

## Decisions

Retain application-specific validation and public schemas where they express Astrograph semantics. Gate the production entry point against the frozen baseline. Keep npm distribution as one universal Mac binary and measure the resulting package before considering packaging changes.

## Risks / Trade-offs

The SDK adds compiled dependencies and may change handshake behavior for incomplete clients. Compare valid-client protocol traces, stdout purity, warmup shutdown and errors in addition to happy-path retrieval.
