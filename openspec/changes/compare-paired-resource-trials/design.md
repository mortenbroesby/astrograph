## Context

benchmarks/local-index/run.py already exports a pinned Git tree, assigns a private cache, alternates binary order and checks four fingerprints against scan-oracle.json. Its cold and restart spans begin before launch. Both end after outer JSON parsing, before semantic validation. The live second query changes the search term. Its edit preserves file size and timestamp. --compare-with also changes ASTROGRAPH_NO_CACHE for the baseline. Uncaught failures interrupt the pair loop.

benchmarks/retrieval.rs provides a Criterion microbenchmark on tiny/price.ts with a fresh or reused server. It excludes grading and shutdown. benchmarks/selected_stdio.py supplies public stdio calls and a bounded EOF wait. Neither existing Python reader imposes a deadline on a blocked response line. Historical report.py grades agent answers. Scripted retrieval yields source evidence and has a different denominator.

## Goals / Non-Goals

Attribute public boundary latency, CPU and peak memory for two release binaries on one pinned public corpus on macOS. Reserve synthetic scale curves, Windows resource collection and opt-in Rust spans for later contracts. Keep processing an instrumented response off the timed search path where possible.

## Decisions

Extend the local-index runner and preserve its old scan comparison. Add equal-mode revision comparison. Reuse its labeled inputs, same-size edit and exact-byte oracle. Use per-condition independent roots and persistent cache directories. Fix mode, query, budget, edit and environment across a pair. Record revision and executable hash, build profile and flags, corpus revision, oracle digest, host, hardware, order, warmup, cache controls and concurrent work. OS page-cache state is uncontrolled unless independently measured.

Use a monotonic clock. Begin launch-to-first-evidence immediately before spawn and stop when the first complete response is received. Count it as usable only after grading succeeds. Time the live follow-up request through its response, restart with populated cache, the post-edit request, and EOF to process exit separately. Preserve existing historical interval definitions and version the new boundary. Grading, archive extraction and edits are outside request intervals. Report timed failures separately with bounded cleanup on timeout.

Record user/system CPU seconds and peak RSS bytes for the measured server process at exit, with collector, original units, conversion, process scope and availability reason. Evaluate native process accounting available on the host. Cache directory size and existing diagnostics may be reported with their actual observation scope. A process high-water mark cannot be subtracted from another high-water mark to attribute memory. CPU accumulated by a long-lived parent across unrelated children cannot isolate concurrent servers. Expose child traversal or background costs as unknown unless the collector covers them explicitly.

Use at least four A/B pairs for the smoke with AB/BA balance. Publish individual observations and paired differences with median and range. Exclude failed pairs from paired differences, list them and reject a quality regression. For collector overhead, pair identical releases with collection enabled and disabled in alternating order on the same host. Measure wall-clock deltas and oracle parity. A noisy distribution leaves overhead unresolved. Shared CI checks grading and record integrity. Timing thresholds require separate calibration.

## Risks / Trade-offs

A faster stale answer or changed coverage cannot establish an improvement. A different host, contended run or unequal cache regime limits inference. Keep failed experiments and recommend the next stage to instrument when the external measurements do not explain a difference.

## Migration Plan

Keep the Criterion command and original local-index records reproducible. Exercise the new comparison on pinned Zustand with clean release builds and publish a sanitized versioned report compatible with the measurement record conventions. After independent review, use the largest unexplained span to choose an internal timing or scale experiment under #238.
