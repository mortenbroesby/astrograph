## Decision

Keep exact range acquisition responsible for source eligibility, UTF-8 bytes and coordinates. Let the response path use the adapter's existing encoder to decide whether that exact range fits. Apply optional verified relationships from the same source snapshot only after a fitting base range is established. Use the existing whole-line retry calculation and preserve the high-budget response and omission order.

A bounded preflight on the exact value is sufficient. The scope does not require opening the source twice, estimating raw bytes as serialized bytes, changing tool arguments, adding longer-lived parser state, or generalizing the relationship extractor.

## Verification

Run the original and retargeted Restart cases through CLI and MCP at 320 bytes and at the existing high budget. Measure caller and destination parses separately. Compare the exact out-of-budget result and subsequent live retry to baseline. For fitting ranges, compare ordinary current source and all verified relationship fields, and exercise an intermediate cap that drops optional data without losing source. Include a scoped Markdown range and the existing non-UI standalone and linked-checkout cases as preserved behavior.
