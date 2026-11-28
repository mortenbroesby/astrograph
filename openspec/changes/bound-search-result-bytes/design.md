## Context

The legacy first text item is itself JSON. Counting the Rust excerpt length or the inner hit array misses bytes written by the outer serialization.

## Decisions

Count the compact JSON of the JSON-RPC result value using the wire serializer. Accept an optional integer max_result_bytes from 320 through 4294967295 inclusive. The minimum allows both the partial-coverage and budget notices to fit with an empty array. Requests below it receive an invalid-argument error. A valid full result that fits is returned unchanged. For oversized successful results, drop lowest-ranked hits until the result and its truncation notices fit. Preserve the first text item's array format and source coverage. Shorten an oversized tool-error diagnostic to a fixed error message.

## Tradeoffs

At most ten hits are returned by the pilot. Measuring candidate prefixes directly keeps the byte count exact when metadata or escaping changes. Omitted budgets keep the ordinary search path. A measurement-based assembler or handle-based continuation belongs with a larger result limit or the selected-source protocol.
