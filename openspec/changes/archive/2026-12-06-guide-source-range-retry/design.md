## Context

The existing source reader finds the exact requested line start and walks lines until EOF or the excerpt limit. At either bound it can already know the last complete line in the accepted prefix. The observed sessions lacked this information and tried several incorrect end lines.

## Decisions

1. Use the existing line scan to form `retry_range` with the original start and last whole line in the available prefix. The retry keeps the original path and continues to use exact inclusive line semantics. Omit a hint when the start line is unavailable or the first selected line alone exceeds the excerpt limit.
2. Keep the failure payload limited to unresolved status, reason, and retry metadata. The transport's serialized byte limit still applies. Current valid requests remain unchanged.
3. Reuse the seven captured requests and independently labelled successful prefixes. Check the returned suggestion against the active source using the recorded calls.

## Scope

Use the existing source reader, range limit and shared rendering. Recovery remains an explicit retry. Citation completeness has its own acceptance criterion.
